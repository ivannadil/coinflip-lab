"""Builder tests for the power check (loop v2 part B: research/drafts/loop-v2/BUILD-SPEC.md B1 to B4;
qlab/research/power.py). PAPER research only.

No test opens var/lab.db: each check reads a temporary ledger with a few made-up family trials. The stored fund prices
(data/cache, read-only) are read only to be resampled, as the check itself reads them; the cards H001, H017, H037,
H043 and H044 are read-only inputs. Nothing here computes a card's returns on the stored data: every engine run is on
made-up panels, and the guard tests (B2) prove it for the check.

Speed (B3): the real-card tests use 3 to 40 simulations; the closed-form calibration uses 300 simulations of a one-fund
made-up panel (about 12 ms each), because its tolerance of 0.10 needs that many to be a real test.
"""
from __future__ import annotations

import argparse
import ast
import json
import math
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from scipy import stats as sps

from qlab import cal, config
from qlab.backtest import engine, stats
from qlab.backtest.engine import CostModel
from qlab.research import budget, cards, ledger, power, runner
from qlab.strategies import stack3
from qlab.strategies.base import Strategy
from tests.synth import panel_from_prices

ROOT = Path(__file__).resolve().parents[1]
CARDS = ROOT / "research" / "hypotheses"
H044 = CARDS / "H044-halloween-five-equity-funds.md"
H001 = CARDS / "H001-overnight-premium-spy.md"
H017 = CARDS / "H017-spy-bollinger-band-reversion.md"
H037 = CARDS / "H037-earnings-announcement-premium.md"
H043 = CARDS / "H043-long-short-stock-stack.md"
REGISTER = ROOT / "research" / "memory" / "not-judgeable.yaml"

STORED = [config.CACHE / "daily" / f"{s}.csv.gz" for s in ("SPY", "DIA", "QQQ", "IWM", "EFA", "VIX", "_IRX")]
needs_stored = pytest.mark.skipif(not all(f.exists() for f in STORED),
                                  reason="no stored fund files on this machine (data/cache)")

# made-up trial Sharpe ratios (per session) for the temporary ledger; none is a lab result
FAMILY_TRIALS = {"calendar_behavioural": [0.009, 0.010, 0.010, 0.030, 0.022, 0.024],
                 "liquidity_provision": [0.018, -0.06, 0.05, None],
                 "event_risk_premium": [0.02, 0.03, -0.01]}


# ====================================================================================================== helpers
def _ledger(path: Path, trials: dict | None = None) -> Path:
    """A temporary research ledger with the lab's schema and a few made-up trials (one row a Sharpe ratio; None: a
    trial without sr_daily)."""
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    for fam, srs in (FAMILY_TRIALS if trials is None else trials).items():
        for i, sr in enumerate(srs):
            metrics = {"mean_excess_annual": 0.01} if sr is None else {"sr_daily": sr, "mean_excess_annual": 0.01}
            con.execute("INSERT INTO trials (hyp_id, family, kind, label, strategy, params, data_until, "
                        "data_fingerprint, code_sha, card_sha, started_at, metrics) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                        (f"X{i}", fam, "baseline", "baseline", "s", "{}", "2021-12-31", "fp", "c", "k",
                         "2026-11-01T00:00:00+00:00", json.dumps(metrics)))
    con.commit()
    con.close()
    return path


@pytest.fixture
def led(tmp_path) -> Path:
    return _ledger(tmp_path / "lab.db")


def _card(tmp_path: Path, src: Path, name: str, **changes) -> Path:
    """A copy of a card file with header fields changed (None removes a field): a draft for the check to read."""
    text = src.read_text()
    _, header, body = text.split("---", 2)
    meta = yaml.safe_load(header)
    for k, v in changes.items():
        if v is None:
            meta.pop(k, None)
        else:
            meta[k] = v
    path = tmp_path / name
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---" + body)
    return path


class OnOff(Strategy):
    """Made-up rule: hold the fund over both segments for `on` sessions, then nothing for `off` sessions (calendar
    only). Its own coin-flip twins slide the pattern by a random number of sessions."""
    name = "power_test_on_off"
    defaults = {"symbol": "AAA", "on": 5, "off": 5}

    def __init__(self, **params):
        super().__init__(**params)
        self.null_panels = []

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def _frames(self, panel, shift=0):
        n, p = len(panel.sessions), self.params
        held = ((np.arange(n) + shift) % (p["on"] + p["off"])) < p["on"]
        w = pd.DataFrame({p["symbol"]: held.astype(float)}, index=panel.sessions)
        return w, w.copy()

    def weights(self, panel):
        return self._frames(panel)

    def null_weights(self, panel, rng):
        self.null_panels.append(panel)
        return self._frames(panel, int(rng.integers(1, 10)))


class AfterDownDay(Strategy):
    """Made-up rule that reads prices: hold the fund on the night after a session whose day fell."""
    name = "power_test_after_down_day"
    defaults = {"symbol": "AAA"}

    @property
    def symbols(self):
        return [self.params["symbol"]]

    def weights(self, panel):
        sym = self.params["symbol"]
        wn, wd = self._zeros(panel)
        wn[sym] = (panel.r_day()[sym] < 0).shift(1, fill_value=False).astype(float).to_numpy()
        return wn, wd


def _iid_panel(T: int = 2520, seed: int = 11, symbols=("AAA",), night_sd=0.004, day_sd=0.008, extra=None,
               night_mu=0.0, day_mu=0.0, rf=0.0) -> object:
    """A made-up panel on the real calendar: iid normal night and day returns with means exactly night_mu and day_mu
    over sessions 1 to T-1 (the sessions a draw takes from), the T-bill rate rf (a year, 0 unless given). `extra`:
    data-only columns {name: values}, kept as given."""
    sess = cal.sessions("2000-01-03", "2014-12-31")[:T]
    rng = np.random.default_rng(seed)
    opens, closes = {}, {}
    for sym in symbols:
        rn, rd = rng.normal(0, night_sd, T), rng.normal(0, day_sd, T)
        rn[1:] += night_mu - rn[1:].mean()
        rd[1:] += day_mu - rd[1:].mean()
        o, c, prev = np.empty(T), np.empty(T), 100.0
        for i in range(T):
            o[i] = prev * (1 + rn[i]) if i else 100.0
            c[i] = o[i] * (1 + rd[i])
            prev = c[i]
        opens[sym], closes[sym] = o, c
    for name, values in (extra or {}).items():
        opens[name], closes[name] = np.asarray(values, dtype=float), np.asarray(values, dtype=float)
    return panel_from_prices(sess, opens, closes, rf=rf)


def _segments(panel, symbols) -> tuple[np.ndarray, np.ndarray]:
    o = panel.fields["o"][list(symbols)].to_numpy(dtype=float)
    c = panel.fields["c"][list(symbols)].to_numpy(dtype=float)
    night = np.full_like(o, np.nan)
    night[1:] = o[1:] / c[:-1] - 1.0
    return night, c / o - 1.0


@pytest.fixture(scope="module")
def h044_window():
    """H044's strategy and real window exactly as the runner builds them (read-only: prices to resample)."""
    card = cards.parse(H044)
    st = runner.make_strategy(card)
    return runner.scored_panel(st, list(card.meta["benchmarks"]), config.VALIDATION_END)


# ====================================================================================================== B1: the answer
@needs_stored
def test_the_answer_holds_every_field_the_spec_names_and_is_the_same_for_the_same_seed(led, h044_window):
    a = power.check(str(H044), 0.05, sims=4, seed=3, ledger=led)
    for key in ("p_g2", "p_g3", "p_g9", "p_all", "g1_ok", "sims", "seed", "edge_annual", "family", "n_family", "window",
                "gates_version", "method", "threshold", "verdict"):
        assert key in a, key
    st, panel = h044_window
    assert a["window"] == [str(panel.sessions[0].date()), str(panel.sessions[-1].date())]
    assert a["window"][1] <= config.VALIDATION_END                              # nothing from the lockbox years
    assert a["family"] == "calendar_behavioural" and a["gates_version"] == "v2"
    assert a["n_family"] == len(FAMILY_TRIALS["calendar_behavioural"]) + 1 + 4      # ledger + baseline + 4 neighbours
    assert a["threshold"] == budget.POWER_MIN and a["sims"] == 4 and a["seed"] == 3 and a["edge_annual"] == 0.05
    assert all(0.0 <= a[k] <= 1.0 for k in ("p_g2", "p_g3", "p_g9", "p_all"))
    assert a["p_all"] <= min(a["p_g2"], a["p_g3"], a["p_g9"])
    assert a["verdict"] in ("judgeable", "not_judgeable") and a["method"].strip().endswith(".")
    assert a["reads_prices"] is False and a["random_signs"] is False                 # a calendar rule: plain draws
    b = power.check(str(H044), 0.05, sims=4, seed=3, ledger=led)
    assert a == b


def test_a_smaller_run_is_the_start_of_a_larger_one_with_the_same_seed():
    win = power.window_source(_iid_panel(T=600), [])
    kw = dict(null_kind="shift", gates_version="v1", t_hurdle=2.0, n_family=3, family_sharpes=[0.01, 0.02],
              edge_annual=0.05, seed=9)
    small = power.simulate(OnOff(), win, sims=3, **kw)["rows"]
    large = power.simulate(OnOff(), win, sims=5, **kw)["rows"]
    assert small == large[:3]


@needs_stored
def test_the_verdict_needs_p_all_at_the_threshold_and_g1(led, monkeypatch):
    def fake(p_all, g1_ok):
        def simulate(*a, **k):
            return {"p_g1": 1.0, "p_g2": 1.0, "p_g3": 1.0, "p_g9": 1.0, "p_all": p_all, "trades_median": 100.0,
                    "years": 20.0, "g1_ok": g1_ok, "rows": []}
        return simulate

    for p_all, g1_ok, want in ((budget.POWER_MIN, True, "judgeable"), (budget.POWER_MIN - 1e-9, True, "not_judgeable"),
                               (1.0, False, "not_judgeable")):
        monkeypatch.setattr(power, "simulate", fake(p_all, g1_ok))
        assert power.check(H044, 0.05, sims=1, ledger=led)["verdict"] == want


def test_g1_is_read_by_the_gate_from_the_median_trade_count():
    assert power.g1_passes(60, 10.0, 2.0, "v1") and power.g1_passes(60, 10.0, 2.0, "v2")
    assert not power.g1_passes(59.5, 30.0, 2.0, "v1")
    assert not power.g1_passes(500, 9.99, 2.0, "v2")
    win = power.window_source(_iid_panel(T=2520), [])                    # 10 years
    out = power.simulate(OnOff(on=100, off=100), win, null_kind="shift", gates_version="v2", t_hurdle=2.0, n_family=3,
                         family_sharpes=[], edge_annual=0.3, sims=3, seed=0)
    assert out["trades_median"] < 60 and out["g1_ok"] is False


@needs_stored
def test_smoke_runs_count_with_the_card_own_trials(led, tmp_path, monkeypatch):
    """The stricter reading: a card's declared smoke runs (prior_trials) are recorded in the family at its run, so
    they count in n_family as its baseline and neighbours do."""
    monkeypatch.setattr(power, "simulate", lambda *a, **k: {"p_g1": 1.0, "p_g2": 1.0, "p_g3": 1.0, "p_g9": 1.0,
                                                            "p_all": 1.0, "trades_median": 99.0, "years": 20.0,
                                                            "g1_ok": True, "rows": []})
    draft = _card(tmp_path, H044, "draft.md", prior_trials=2, neighbors=[{"label": "one", "params": {"last_month": 3}}])
    r = power.check(draft, 0.05, sims=1, ledger=led)
    assert r["n_family"] == len(FAMILY_TRIALS["calendar_behavioural"]) + 1 + 1 + 2


# ====================================================================================================== B1: refusals
def test_refusals_are_plain_value_errors(tmp_path, led):
    with pytest.raises(ValueError, match="edge"):
        power.check(H044, None, sims=1, ledger=led)
    for bad in (-0.01, float("nan"), float("inf"), 2.0, True, "0.02"):
        with pytest.raises(ValueError, match="edge"):
            power.check(H044, bad, sims=1, ledger=led)
    with pytest.raises(ValueError, match="cannot read the card"):
        power.check(tmp_path / "no-such-card.md", 0.02, sims=1, ledger=led)
    (tmp_path / "broken.md").write_text("no header here\n")
    with pytest.raises(ValueError, match="cannot read the card"):
        power.check(tmp_path / "broken.md", 0.02, sims=1, ledger=led)
    with pytest.raises(ValueError, match="cannot read the card"):
        power.check(_card(tmp_path, H044, "nofam.md", family=None), 0.02, sims=1, ledger=led)
    with pytest.raises(ValueError, match="unknown engine"):
        power.check(_card(tmp_path, H044, "weekly.md", engine="weekly"), 0.02, sims=1, ledger=led)
    with pytest.raises(ValueError, match="twin"):
        power.check(_card(tmp_path, H044, "na.md", null="n/a"), 0.02, sims=1, ledger=led)
    with pytest.raises(ValueError, match="sims"):
        power.check(H044, 0.02, sims=0, ledger=led)
    with pytest.raises(ValueError, match="strategy"):
        power.check(_card(tmp_path, H044, "nostrat.md", strategy="no_such_rule"), 0.02, sims=1, ledger=led)


def test_a_missing_or_empty_ledger_is_refused_and_never_created(tmp_path):
    gone = tmp_path / "var" / "lab.db"
    with pytest.raises(ValueError, match="no research ledger"):
        power.check(H044, 0.02, sims=1, ledger=gone)
    assert not gone.exists() and not gone.parent.exists()
    empty = _ledger(tmp_path / "empty.db", trials={})
    with pytest.raises(ValueError, match="holds no trial"):
        power.check(H044, 0.02, sims=1, ledger=empty)
    (tmp_path / "not-a-db.db").write_text("hello")
    with pytest.raises(ValueError, match="cannot read the research ledger"):
        power.ledger_family("calendar_behavioural", tmp_path / "not-a-db.db")


@needs_stored
def test_the_ledger_is_only_read(led):
    before = led.read_bytes()
    power.check(H044, 0.02, sims=2, ledger=led)
    assert led.read_bytes() == before
    n, sharpes, _ = power.ledger_family("liquidity_provision", led)
    assert n == 4 and sharpes == [0.018, -0.06, 0.05]          # the trial without sr_daily counts and has no Sharpe


# ====================================================================================================== stock cards
def test_a_stock_card_gets_g9_alone_from_its_published_sharpe(led, tmp_path):
    r = power.check(H037, None, ledger=led, sharpe_annual=1.6)
    sessions = len(cal.sessions("2017-01-03", "2021-12-31"))
    n_family = len(FAMILY_TRIALS["event_risk_premium"]) + 1 + 4
    bar = power.g9_bar(sessions, n_family, FAMILY_TRIALS["event_risk_premium"])
    want = sps.norm.cdf((1.6 - bar) * math.sqrt(sessions / config.TRADING_DAYS))
    assert r["p_g2"] is None and r["p_g3"] is None
    assert r["p_g9"] == pytest.approx(want, abs=1e-12) and r["p_all"] == r["p_g9"]
    assert r["n_family"] == n_family and r["window"] == ["2017-01-03", "2021-12-31"]
    assert "G1, G2 and G3 were not simulated" in r["method"] and "counted run still applies every gate" in r["method"]
    assert r["g1_ok"] is None and r["simulated"] is False
    # PLAN.md item 2 (the lead's answer of 2026-12-16): a stock card's verdict is the G9 bar alone
    assert r["verdict"] == ("judgeable" if want >= budget.POWER_MIN else "not_judgeable")
    low, high = (power.check(H037, None, ledger=led, sharpe_annual=s) for s in (0.5, 3.0))
    assert low["p_all"] < budget.POWER_MIN and low["verdict"] == "not_judgeable" and low["g1_ok"] is None
    assert high["p_all"] >= budget.POWER_MIN and high["verdict"] == "judgeable" and high["g1_ok"] is None
    with pytest.raises(ValueError, match="sharpe_annual"):
        power.check(H037, 0.02, ledger=led)
    drafted = _card(tmp_path, H037, "draft.md", power={"sharpe_annual": 0.4, "source": "made up"})
    assert power.check(drafted, None, ledger=led)["sharpe_annual"] == 0.4
    ls = power.check(H043, None, ledger=led, sharpe_annual=2.0)                 # the long-short engine, too
    assert ls["simulated"] is False and ls["window"] == ["2017-02-01", "2021-12-31"] and ls["p_g2"] is None


def test_g9_bar_is_the_method_of_a2():
    # research/drafts/loop-v2/g9_bars.out.txt, "(a new family)": 5 trials, the count alone
    assert power.g9_bar(1259, 5, []) == pytest.approx(1.27, abs=0.01)
    assert power.g9_bar(5040, 5, []) == pytest.approx(0.63, abs=0.01)
    assert power.g9_bar(7270, 5, []) == pytest.approx(0.53, abs=0.01)
    assert power.g9_bar(5040, 10, []) == pytest.approx(0.72, abs=0.01)
    wide = [-0.1, 0.0, 0.1]                       # a spread wider than chance sets the variance
    assert power.g9_bar(5040, 10, wide) > power.g9_bar(5040, 10, [])
    # at the bar, a normal series' deflated Sharpe ratio is the gate's 0.95
    T = 5040
    z = np.random.default_rng(1).standard_normal(T // 2)
    z = np.concatenate([z, -z])
    z = (z - z.mean()) / z.std(ddof=1)
    x = 0.01 * z + 0.01 * power.g9_bar(T, 10, []) / math.sqrt(config.TRADING_DAYS)
    assert stats.dsr(x, 10, []) == pytest.approx(0.95, abs=0.01)


# ====================================================================================================== B2: the guard
class _Guard:
    """Raises when the engine is handed a panel whose returns are the real window's: all of them, or any session's
    returns on its own real date (every series and both segments of it). Counts the runs it saw."""

    def __init__(self, real):
        self.real = real
        self.runs = 0

    def __call__(self, orig):
        def run(w_night, w_day, panel, costs=None):
            self.runs += 1
            syms = list(w_night.columns)
            rn, rd = _segments(self.real, syms)
            sn, sd = _segments(panel, syms)
            if np.array_equal(rn, sn, equal_nan=True) and np.array_equal(rd, sd, equal_nan=True):
                raise AssertionError("the engine ran on the real window's returns")
            same = (np.isclose(sn, rn, rtol=0, atol=1e-12).all(axis=1)
                    & np.isclose(sd, rd, rtol=0, atol=1e-12).all(axis=1))
            if same[1:].any():
                raise AssertionError(f"{int(same[1:].sum())} sessions carry their own real returns")
            return orig(w_night, w_day, panel, costs)
        return run


@needs_stored
def test_the_guard_fires_on_the_real_window(h044_window):
    st, real = h044_window
    guarded = _Guard(real)(engine.run_backtest)
    wn, wd = st.weights(_iid_like(real))
    with pytest.raises(AssertionError, match="real window"):
        guarded(wn, wd, real)


def _iid_like(real):
    """A made-up panel on the real window's sessions and symbols (so a rule can choose positions to hand the guard)."""
    return power.synthetic(power.window_source(real, []), power.draw(power.window_source(real, []),
                                                                     np.random.default_rng(0)))


@needs_stored
def test_during_check_the_engine_and_the_rule_never_see_the_real_window(led, h044_window, monkeypatch):
    st, real = h044_window
    guard = _Guard(real)
    monkeypatch.setattr(engine, "run_backtest", guard(engine.run_backtest))
    monkeypatch.setattr(runner, "run_backtest", guard(runner.run_backtest))
    seen = []
    plain = stack3.HalloweenFunds.weights

    def weights(self, panel):
        closes = panel.fields["c"]
        same = closes.to_numpy() == real.fields["c"].reindex(panel.sessions)[closes.columns].to_numpy()
        seen.append(bool(same.all()))
        return plain(self, panel)

    monkeypatch.setattr(stack3.HalloweenFunds, "weights", weights)
    r = power.check(H044, 0.05, sims=3, ledger=led)
    assert guard.runs >= 2 * 3 and seen and not any(seen)
    assert r["sims"] == 3


@needs_stored
def test_the_planted_pnl_uses_only_synthetic_returns(h044_window):
    st, real = h044_window
    win = power.window_source(real, [])
    T, years = len(real.sessions), len(real.sessions) / config.TRADING_DAYS
    src = power.draw(win, np.random.default_rng([7, 0]))
    one = power.simulate_once(st, win, src, edge_annual=0.05, null_kind="shift", twin_seed=1)
    syn, planted, base, res = one["synthetic"], one["planted"], one["base"], one["result"]
    syms = list(base.symbols)
    order = [win.resampled.index(s) for s in syms]
    # the synthetic returns are the drawn sessions' real returns (a rearrangement), never on their own dates, each
    # night and day moved by its fund's fixed shift to the common night/day mean
    sn, sd = _segments(syn, syms)
    assert np.allclose(sn[1:], (win.night[src] + win.shift_night)[1:, order], rtol=0, atol=1e-12)
    assert np.allclose(sd, (win.day[src] + win.shift_day)[:, order], rtol=0, atol=1e-12)
    assert not (src == np.arange(T)).any()
    # the planted panel differs from it by the planted edge alone, on exactly the held segments, k times the weight
    pn, pd_ = _segments(planted, syms)
    W = base.W
    assert np.allclose(pn[1:] - sn[1:], one["night_add"][1:, order], rtol=0, atol=1e-12)
    assert np.allclose(pd_ - sd, one["day_add"][:, order], rtol=0, atol=1e-12)
    added = np.empty_like(W)
    added[0::2], added[1::2] = one["night_add"][:, order], one["day_add"][:, order]
    assert np.array_equal(added != 0, W != 0)
    assert np.allclose(added[W != 0], one["k"] * np.abs(W[W != 0]))
    # the engine's extra P&L is the edge a year; positions and costs are unchanged
    extra = ((res.W * res.X).sum() - (base.W * base.X).sum()) / years
    assert extra == pytest.approx(0.05, abs=1e-9)
    assert np.array_equal(res.W, base.W) and np.allclose(res.cost, base.cost)
    # what is not a price stays real
    for key in ("v", "dividend"):
        pd.testing.assert_frame_equal(syn.fields[key], real.fields[key])
        pd.testing.assert_frame_equal(planted.fields[key], real.fields[key])
    for key in real.aux:
        pd.testing.assert_series_equal(syn.aux[key], real.aux[key])


def test_power_imports_no_writer_and_opens_the_ledger_read_only():
    src = Path(power.__file__).read_text()
    tree = ast.parse(src)
    allowed = {"ledger": {"count_trials", "family_trials"}, "runner": {"make_strategy", "scored_panel", "twins"}}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[-1]
            names = {a.name for a in node.names}
            if mod in allowed:
                assert names <= allowed[mod], (mod, names)
            if node.level and not node.module:                       # from . import ...
                assert not names & {"ledger", "runner", "reports", "stock_runner", "ls_runner"}, names
        if isinstance(node, ast.Import):
            assert not any(a.name.endswith((".ledger", ".runner", ".reports")) for a in node.names)
    writers = {"record_trial", "record_verdict", "set_status", "upsert_hypothesis", "record_lockbox", "add_paper",
               "connect", "_write_report", "run_prelock", "run_lockbox", "run_fdr", "noise_test", "rerender",
               "refresh_derived", "ensure_dirs", "ledger", "runner"}
    assert not writers & set(vars(power))
    connects = [n for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
                and n.func.attr == "connect"]
    assert connects and all("mode=ro" in ast.unparse(n.args[0]) for n in connects)


def test_twin_counts_are_400_and_runner_gets_its_own_back():
    before = (runner.N_TWINS_SHIFT, runner.N_TWINS_CUSTOM)
    with pytest.raises(RuntimeError):
        with power._twin_count(power.N_TWINS):
            assert runner.N_TWINS_SHIFT == runner.N_TWINS_CUSTOM == 400
            raise RuntimeError("an error inside")
    assert (runner.N_TWINS_SHIFT, runner.N_TWINS_CUSTOM) == before
    win = power.window_source(_iid_panel(T=600), [])
    one = power.simulate_once(OnOff(), win, power.draw(win, np.random.default_rng(1)), edge_annual=0.02,
                              null_kind="shift")
    assert one["twins"]["n_twins"] == 400 and (runner.N_TWINS_SHIFT, runner.N_TWINS_CUSTOM) == before


def test_the_card_own_twins_choose_on_the_panel_the_rule_saw():
    win = power.window_source(_iid_panel(T=400), [])
    rule = OnOff()
    one = power.simulate_once(rule, win, power.draw(win, np.random.default_rng(2)), edge_annual=0.2,
                              null_kind="custom", twin_seed=4)
    assert one["twins"]["n_twins"] == 400 and len(rule.null_panels) == 400
    seen_c = one["synthetic"].fields["c"]
    assert all(p.fields["c"].equals(seen_c) for p in rule.null_panels)
    assert not one["planted"].fields["c"].equals(seen_c)


def test_the_paired_twin_kind_runs():
    class Nights(OnOff):
        name = "power_test_nights"

        def weights(self, panel):
            wn, wd = self._zeros(panel)
            wn[:] = 1.0
            return wn, wd

    win = power.window_source(_iid_panel(T=1000), [])
    out = power.simulate(Nights(), win, null_kind="paired_night_day", gates_version="v2", t_hurdle=2.0, n_family=1,
                         family_sharpes=[], edge_annual=0.3, sims=5, seed=0)
    assert out["p_g3"] == 1.0                     # t about 4: far from the size where the gate reads p 0.0 as missing


# ====================================================================================================== the draws
def test_no_session_lands_on_its_own_date_and_data_only_series_stay_real():
    rate = np.linspace(-0.5, 1.5, 300)                       # a spread that crosses zero: not a price
    panel = _iid_panel(T=300, symbols=("AAA", "BBB"), extra={"RATE": rate})
    with pytest.raises(ValueError, match="not a price"):
        power.window_source(panel, [])
    win = power.window_source(panel, ["RATE"])
    assert win.resampled == ["AAA", "BBB"] and win.kept == ["RATE"]
    rng = np.random.default_rng(3)
    for _ in range(50):
        src = power.draw(win, rng)
        assert len(src) == 300 and not (src == np.arange(300)).any() and set(src) <= set(win.pool)
    syn = power.synthetic(win, src)
    for key in ("o", "h", "l", "c", "raw_o", "raw_c", "v"):
        pd.testing.assert_series_equal(syn.fields[key]["RATE"], panel.fields[key]["RATE"])
    W = np.zeros((600, 2))
    W[5, 1] = 1.0
    with pytest.raises(ValueError, match="data-only"):
        power.plant(win, W, ["AAA", "RATE"], 0.05)


def test_the_manifest_marks_t10y3m_as_data_only():
    man = config.CACHE / "manifest.json"
    if not man.exists() or "T10Y3M" not in json.loads(man.read_text()):
        pytest.skip("no cache manifest with T10Y3M on this machine")
    assert power.data_only(["SPY", "T10Y3M", "IEF"]) == ["T10Y3M"]


def test_random_signs_keep_sizes_and_co_movement_around_each_kind_target():
    win = power.window_source(_iid_panel(T=800, symbols=("AAA", "BBB"), night_mu=4e-4, day_mu=5e-5, rf=0.04), [])
    assert win.night_interest > 0 and not np.allclose(win.target_night, win.target_day)
    rng = np.random.default_rng(5)
    src, signs = power.draw(win, rng), power.draw_signs(800, rng)
    syn = power.synthetic(win, src, signs=signs)
    n, d = _segments(syn, win.resampled)
    for got, real, kind_mean, m, s in ((n[1:], win.night[src][1:], win.mean_night, win.target_night, signs[1:, 0]),
                                       (d, win.day[src], win.mean_day, win.target_day, signs[:, 1])):
        assert np.allclose(np.abs(got - m), np.abs(real - kind_mean), rtol=0, atol=1e-12)     # sizes kept
        flipped = s < 0
        assert np.allclose(got[flipped] - m, -(real[flipped] - kind_mean), rtol=0, atol=1e-12)  # one sign, both funds
        assert np.allclose(got[~flipped] - m, real[~flipped] - kind_mean, rtol=0, atol=1e-12)
    o, c = syn.fields["o"].to_numpy(), syn.fields["c"].to_numpy()
    assert (syn.fields["h"].to_numpy() >= np.maximum(o, c) - 1e-12).all()
    assert (syn.fields["l"].to_numpy() <= np.minimum(o, c) + 1e-12).all()


def test_nights_and_days_match_after_the_night_interest_and_a_session_keeps_its_drift():
    """The lead's answers of 2026-12-16: in every draw a night less the T-bill interest the engine books on it has the
    same mean as a day, (m_n + m_d - r) / 2, and a session's mean is unchanged (the shifts cancel)."""
    panel = _iid_panel(T=1200, symbols=("AAA", "BBB"), night_mu=4e-4, day_mu=5e-5, rf=0.04)
    win = power.window_source(panel, [])
    booked = engine.segment_returns(panel, ["AAA"])[1][0::2]            # the interest the engine books on each night
    r = booked[win.pool].mean()
    assert r > 0 and win.night_interest == pytest.approx(r, rel=1e-12)
    nights, days = win.night[win.pool] + win.shift_night, win.day[win.pool] + win.shift_day
    assert np.allclose((nights - booked[win.pool, None]).mean(axis=0), days.mean(axis=0), rtol=0, atol=1e-15)
    assert np.allclose(nights.mean(axis=0), win.target_night) and np.allclose(days.mean(axis=0), win.target_day)
    assert np.allclose(win.target_night, (4e-4 + 5e-5 + r) / 2) and np.allclose(win.target_day, (4e-4 + 5e-5 - r) / 2)
    assert np.allclose(win.shift_night + win.shift_day, 0.0)
    src = power.draw(win, np.random.default_rng(8))
    n, d = _segments(power.synthetic(win, src), win.resampled)
    assert np.allclose(n[1:], (win.night[src] + win.shift_night)[1:], rtol=0, atol=1e-12)
    assert np.allclose(d, win.day[src] + win.shift_day, rtol=0, atol=1e-12)


@needs_stored
def test_a_night_day_card_finds_no_overnight_premium_with_no_edge(led):
    """H001 (SPY overnight; its twins compare the held nights with the days not held). Before a night less its T-bill
    interest got the mean of a day, 35 of 40 such draws beat the twins: the real overnight premium. p_all was 0 even
    then (G9 stopped it), so the test pins G3 as well. At this setting (40 draws) seeds 0 to 9 gave G3 pass rates of 0
    to 0.10, 22 of 400 draws in all (about the 5% chance allows), so the limit of 0.15 is not met by luck."""
    r = power.check(H001, 0.0, sims=40, seed=0, ledger=led)
    assert r["null"] == "paired_night_day" and r["random_signs"] is False
    assert r["p_all"] <= 0.10 and r["p_g3"] <= 0.15


@needs_stored
def test_a_large_edge_on_h001_almost_always_passes(led):
    """20% a year: large, and below the size at which the night/day t passes about 8.3 and gates.py reads its p of
    exactly 0.0 as missing (at 30% a year most draws fail G3 that way, as the counted run would)."""
    r = power.check(H001, 0.20, sims=20, seed=0, ledger=led)
    assert r["p_all"] >= 0.90 and r["verdict"] == "judgeable"


def test_a_rule_that_reads_prices_is_found_and_a_calendar_rule_is_not():
    win = power.window_source(_iid_panel(T=500), [])
    assert power.reads_prices(OnOff(), win) is False
    assert power.reads_prices(AfterDownDay(), win) is True


@needs_stored
def test_a_price_rule_does_not_replay_its_own_pattern_with_no_edge(led):
    """H017 (a Bollinger band rule) reads the prices it trades. With no planted edge its coin-flip twins must win about
    as often as chance says (5%): the check's draws keep no order of moves for it to trade on."""
    r = power.check(H017, 0.0, sims=40, seed=0, ledger=led)
    assert r["reads_prices"] is True and r["random_signs"] is True
    assert r["p_g3"] <= 0.15 and r["p_all"] <= 0.10
    assert "random sign" in r["method"]


# ====================================================================================================== B3: calibration
def _theory(win, rule, edge: float, hurdle: float) -> float:
    """Phi(mean * sqrt(years) / sigma - hurdle) for the fixed on/off rule on iid sessions drawn from the window: the
    rule's annual mean after costs and its annual volatility, from the window's own sessions and the planted edge."""
    panel = win.panel
    res = engine.run_backtest(*rule.weights(panel), panel, CostModel())           # made-up data: positions and costs
    T = len(panel.sessions)
    years = T / config.TRADING_DAYS
    W = res.W[:, 0]
    f = ((W[0::2] + W[1::2]) > 0).mean()
    s = (1 + win.night[win.pool, 0]) * (1 + win.day[win.pool, 0]) - 1
    k = edge * years / (W ** 2).sum()
    add = 2 * k + k * k
    m1, m2 = s.mean() + add, (s ** 2).mean() + 2 * add * s.mean() + add * add
    mean = (f * m1 - res.cost.sum() / T) * config.TRADING_DAYS
    sigma = math.sqrt((f * m2 - (f * m1) ** 2) * config.TRADING_DAYS)
    return float(sps.norm.cdf(mean * math.sqrt(years) / sigma - hurdle))


@pytest.mark.parametrize("random_signs", [False, True])
def test_closed_form_p_g2_is_normal_theory_within_ten_points(random_signs):
    """One made-up fund with iid normal night and day returns, a fixed five-on five-off pattern and a planted edge at
    three sizes (theory about 0.2, 0.5 and 0.8): the core's simulated G2 pass rate (gates v1, t hurdle 2.0) is within
    0.10 of Phi(mean * sqrt(years) / sigma - hurdle). 300 simulations a size; with random signs, the middle size."""
    win = power.window_source(_iid_panel(T=2520), [])
    rule, hurdle = OnOff(), 2.0
    years = len(win.panel.sessions) / config.TRADING_DAYS
    res = engine.run_backtest(*rule.weights(win.panel), win.panel, CostModel())
    f = ((res.W[0::2, 0] + res.W[1::2, 0]) > 0).mean()
    s = (1 + win.night[win.pool, 0]) * (1 + win.day[win.pool, 0]) - 1
    sigma0 = math.sqrt((f * (s ** 2).mean() - (f * s.mean()) ** 2) * config.TRADING_DAYS)
    targets = (0.5,) if random_signs else (0.2, 0.5, 0.8)
    for target in targets:
        edge = ((sps.norm.ppf(target) + hurdle) * sigma0 / math.sqrt(years) + res.cost.sum() / years
                - config.TRADING_DAYS * f * s.mean())
        want = _theory(win, rule, edge, hurdle)
        got = power.simulate(rule, win, null_kind="shift", gates_version="v1", t_hurdle=hurdle, n_family=1,
                             family_sharpes=[], edge_annual=edge, sims=300, seed=5, random_signs=random_signs)
        assert abs(got["p_g2"] - want) <= 0.10, (target, edge, want, got["p_g2"])


@needs_stored
def test_zero_edge_on_h044_rarely_passes(led):
    r = power.check(H044, 0.0, sims=40, seed=0, ledger=led)
    assert r["p_all"] <= 0.10 and r["verdict"] == "not_judgeable"


@needs_stored
def test_a_large_edge_on_h044_almost_always_passes(led):
    r = power.check(H044, 0.30, sims=20, seed=0, ledger=led)
    assert r["p_all"] >= 0.90 and r["g1_ok"] is True and r["verdict"] == "judgeable"


# ===================================================================================================== B4: the register
def _answer(**over) -> dict:
    base = {"verdict": "not_judgeable", "simulated": True, "sims": 200, "card": "research/drafts/x/draft.md",
            "title": "A made-up idea", "family": "calendar_behavioural", "edge_annual": 0.02, "p_all": 0.1234567,
            "p_g2": 0.9, "p_g3": 0.3, "p_g9": 0.2, "reason": "p_all 0.12 is below the threshold 0.50"}
    return {**base, **over}


def test_the_register_is_the_budget_file_and_well_formed():
    """Well-formedness only (build lesson 1): the register grows as ideas are refused, so no test pins its entries."""
    assert Path(budget.NOT_JUDGEABLE_FILE).resolve() == REGISTER.resolve()
    data = yaml.safe_load(REGISTER.read_text())
    assert isinstance(data, dict) and isinstance(data.get("refused"), list)
    for e in data["refused"]:
        assert list(e) == list(power.REGISTER_FIELDS)


def test_refuse_appends_only_a_full_not_judgeable_answer(tmp_path):
    reg = tmp_path / "not-judgeable.yaml"
    reg.write_text("refused: []\n")                     # the register as built (BUILD-SPEC B4)
    one = power.refuse(_answer(), path=reg, today="2026-12-17")
    assert one["written"] and list(one["entry"]) == list(power.REGISTER_FIELDS)
    data = yaml.safe_load(reg.read_text())["refused"]
    assert data == [one["entry"]] and data[0]["date"] == "2026-12-17" and data[0]["p_all"] == 0.1235
    assert data[0]["code_sha"] == cards.code_sha()
    two = power.refuse(_answer(card="research/drafts/y.md", simulated=False, sims=None, p_g2=None, p_g3=None,
                               edge_annual=None), path=reg, today="2026-12-18")
    again = yaml.safe_load(reg.read_text())["refused"]
    assert two["written"] and again[0] == data[0] and again[1] == two["entry"] and len(again) == 2
    text = reg.read_text()
    for skipped, word in ((power.refuse(_answer(verdict="judgeable"), path=reg), "judgeable: nothing written"),
                          (power.refuse(_answer(sims=20), path=reg), "trial run of 20")):
        assert not skipped["written"] and word in skipped["message"]
    assert reg.read_text() == text
    reg.write_text("refused: not a list\n")
    with pytest.raises(ValueError, match="not a list"):
        power.refuse(_answer(), path=reg)
    assert reg.read_text() == "refused: not a list\n"


def _parser():
    ap = argparse.ArgumentParser()
    power.register(ap.add_subparsers())
    return ap


def _canned(sims=200, seed=0, ledger="lab.db", edge=0.02, **over) -> dict:
    """A whole made-up answer of a simulated check, as render and power_block read it."""
    return {**_answer(sims=sims, edge_annual=edge), "seed": seed, "t_hurdle": 2.0, "gates_version": "v2",
            "null": "shift", "twins": 400, "n_family": 12, "trades_median": 80.0, "years": 20.0, "g1_ok": True,
            "threshold": 0.5, "window": ["2001-08-27", "2021-12-31"], "n_family_in_ledger": 7, "card_trials": 5,
            "ledger": str(ledger), "method": "made up.", **over}


def test_the_power_block_is_ready_to_paste_with_the_edge_as_a_fraction():
    text = power.power_block(_canned(verdict="judgeable", p_all=0.625, edge=0.025), today="2026-12-17")
    comments = [line for line in text.splitlines() if line.startswith("#")]
    assert comments and any("cards.parse refuses it while source is empty" in c for c in comments)
    assert yaml.safe_load(text) == {"power": {"checked_on": "2026-12-17", "sims": 200, "p_all": 0.625,
                                              "verdict": "judgeable", "edge_annual": 0.025, "source": ""}}
    stock = {**_answer(simulated=False, edge_annual=None, verdict="judgeable", p_all=0.8123456), "sharpe_annual": 1.6}
    block = yaml.safe_load(power.power_block(stock, today="2026-12-17"))["power"]
    assert block["sharpe_annual"] == 1.6 and "edge_annual" not in block and block["source"] == ""
    assert block["p_all"] == 0.8123 and block["verdict"] == "judgeable"


def test_the_command_reads_the_edge_in_percent_and_records_only_where_told(tmp_path, led, monkeypatch, capsys):
    reg = tmp_path / "reg.yaml"
    reg.write_text("refused: []\n")
    monkeypatch.setattr(budget, "NOT_JUDGEABLE_FILE", reg)
    real_register = REGISTER.read_bytes()
    got = {}

    def fake_check(card, edge_annual, sims=200, seed=0, ledger=None, sharpe_annual=None):
        got.update(edge=edge_annual, sims=sims, seed=seed, ledger=ledger)
        return _canned(sims=sims, seed=seed, ledger=led)

    monkeypatch.setattr(power, "check", fake_check)
    args = _parser().parse_args(["power", str(H044), "--edge", "5", "--seed", "2", "--ledger", str(led), "--refuse"])
    assert args.fn(args) == 0
    assert got == {"edge": pytest.approx(0.05), "sims": 200, "seed": 2, "ledger": str(led)}
    out = capsys.readouterr().out
    assert "PAPER" in out and "recorded in" in out and "power:" in out and "source: ''" in out
    assert len(yaml.safe_load(reg.read_text())["refused"]) == 1
    args = _parser().parse_args(["power", str(H044), "--edge", "5", "--sims", "20", "--ledger", str(led), "--refuse"])
    assert args.fn(args) == 0 and "not recorded" in capsys.readouterr().out
    assert len(yaml.safe_load(reg.read_text())["refused"]) == 1
    assert REGISTER.read_bytes() == real_register


def test_the_card_edge_is_a_fraction_the_command_edge_is_percent_and_both_meet_the_guard(tmp_path, led, monkeypatch,
                                                                                         capsys):
    """The card's power: edge_annual is a fraction a year (0.02 is 2%); --edge is in percent (2 is 2%). Both go
    through the same guard in check: more than 100% a year is refused."""
    for argv in ([str(H044), "--edge", "150"],
                 [str(_card(tmp_path, H044, "pct.md", power={"edge_annual": 3}))],          # 3% typed as a fraction
                 [str(_card(tmp_path, H044, "big.md", power={"edge_annual": 1.5}))]):
        args = _parser().parse_args(["power", *argv, "--ledger", str(led)])
        assert args.fn(args) == 2 and "at most 1.0" in capsys.readouterr().out
    seen = []

    def spy(card, edge_annual, sims=200, seed=0, ledger=None, sharpe_annual=None):
        seen.append(power.edge(edge_annual))                     # the guard check() applies first
        return _canned(sims=sims, seed=seed, ledger=ledger, edge=edge_annual)

    monkeypatch.setattr(power, "check", spy)
    fraction = _card(tmp_path, H044, "fraction.md", power={"edge_annual": 0.02})
    for argv in ([str(fraction)], [str(H044), "--edge", "2"]):
        args = _parser().parse_args(["power", *argv, "--ledger", str(led)])
        assert args.fn(args) == 0
    assert seen == [0.02, 0.02]
    assert capsys.readouterr().out.count("edge_annual: 0.02\n") == 2       # the block pasted back is the fraction


def test_the_command_refuses_without_an_edge(tmp_path, led, capsys):
    args = _parser().parse_args(["power", str(H044), "--ledger", str(led)])
    assert args.fn(args) == 2 and "refused" in capsys.readouterr().out
    drafted = _card(tmp_path, H044, "draft.md", power={"edge_annual": -0.5})
    args = _parser().parse_args(["power", str(drafted), "--ledger", str(led)])
    assert args.fn(args) == 2 and "edge" in capsys.readouterr().out


@needs_stored
def test_the_command_end_to_end_writes_nothing_but_its_answer(tmp_path, led, capsys):
    """A short trial run through the command: it prints the answer, records nothing (a trial run), leaves the ledger
    and the real register as they were."""
    real_register, ledger_bytes = REGISTER.read_bytes(), led.read_bytes()
    args = _parser().parse_args(["power", str(H044), "--edge", "3", "--sims", "3", "--ledger", str(led), "--refuse"])
    assert args.fn(args) == 0
    out = capsys.readouterr().out
    assert "G2" in out and "G3" in out and "G9" in out and "Verdict" in out
    assert ("not recorded" in out) or ("judgeable: nothing written" in out)
    assert REGISTER.read_bytes() == real_register and led.read_bytes() == ledger_bytes
