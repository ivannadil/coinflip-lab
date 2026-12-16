"""The builder's tests for Stack 3 (card H044; research/drafts/stack-3/BUILD-CONTRACT.md): the strategy
(qlab/strategies/stack3.py), the card's noise test (qlab/research/h044_noise.py and `qlab noise-test --h044`) and the
counted run's wait for it (runner.check_h044_noise in run_prelock).

Made-up prices only for anything that computes a return (tests/synth.random_panel on the real exchange calendar, each
fund starting on its stored first date, with or without a planted edge). The stored data is read through data/cache,
read-only, only for dates, the presence of opens and closes, weights and runs counted from weights (the contract's
section 4); those tests skip on a machine without the files. Nothing here computes a return, mean, Sharpe ratio,
p-value or gate verdict of H044, its neighbours or its chance rules on the stored data. PAPER research only.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from qlab import cal, config
from qlab.backtest import leak, metrics, stats
from qlab.backtest.engine import CostModel, run_backtest
from qlab.data.panel import Panel
from qlab.research import cards, gates, h044_noise, ledger, ls_noise, runner, stack_noise
from qlab.research.runner import PipelineError
from qlab.strategies import incubator as inc
from qlab.strategies import stack3
from qlab.strategies.base import Strategy
from qlab.strategies.stack3 import HalloweenFunds

from .synth import random_panel

ROOT = Path(__file__).resolve().parents[1]
CARD = cards.parse(ROOT / "research" / "hypotheses" / "H044-halloween-five-equity-funds.md")
FUNDS = ["SPY", "DIA", "QQQ", "IWM", "EFA"]
SIX = ["G1", "G2", "G3", "G4", "G5", "G9"]
# the stored first closes (data/cache/manifest.json on 2026-12-13); every price below is made up
FIRST = {"SPY": "1993-01-29", "DIA": "1998-01-20", "QQQ": "1999-03-10", "IWM": "2000-05-26", "EFA": "2001-08-27",
         "EEM": "2003-04-14"}
WINDOW = cal.sessions("2001-08-27", "2021-12-31")      # the card's window (the made-up panels give the same)


def ts(s):
    return pd.Timestamp(s)


def sessions_only(sess) -> Panel:
    """A panel with sessions and nothing else: a rule that reads only the calendar runs on it."""
    return Panel(pd.DatetimeIndex(sess), {}, {})


# ===================================================================================================== made-up markets
_PANELS: dict = {}


def made_up(symbols, planted=None, seed=7) -> Panel:
    """Random-walk prices for `symbols` from 1993 to 2021, each fund empty before its stored first date. planted=c adds
    0.3% to every day segment that chance rule c holds on the card's window (a known edge, for a positive control)."""
    key = (tuple(sorted(symbols)), planted, seed)
    if key not in _PANELS:
        bonus = None
        if planted is not None:
            w, _ = h044_noise.chance_weights(sessions_only(WINDOW), ["X"], planted)
            bonus = pd.Series(np.where(w["X"].to_numpy() > 0, 0.003, 0.0), index=WINDOW)
        p = random_panel("1993-01-04", "2021-12-31", symbols=key[0], seed=seed, bonus=bonus)
        for s in key[0]:
            before = p.sessions < ts(FIRST.get(s, "1993-01-04"))
            for frame in p.fields.values():
                frame.loc[before, s] = np.nan
        _PANELS[key] = p
    return _PANELS[key]


def runs(seg_weights: np.ndarray) -> int:
    """Runs of consecutive held segments in one fund (night, day, night, ...): its trades."""
    held = np.asarray(seg_weights) > 0
    return int((np.diff(held.astype(int), prepend=0) == 1).sum())


def interleave(wn: pd.DataFrame, wd: pd.DataFrame, fund: str) -> np.ndarray:
    seg = np.empty(2 * len(wn))
    seg[0::2], seg[1::2] = wn[fund].to_numpy(), wd[fund].to_numpy()
    return seg


# =====================================================================================================================
# 1. The strategy
# =====================================================================================================================
def test_defaults_name_symbols_and_registration():
    s = HalloweenFunds()
    assert s.name == "halloween_funds" and s.params == {"funds": ("SPY", "DIA", "QQQ", "IWM", "EFA"),
                                                        "first_month": 11, "last_month": 4}
    assert s.symbols == FUNDS and s.months == (11, 12, 1, 2, 3, 4)
    assert inc.REGISTRY["halloween_funds"] is HalloweenFunds
    made = inc.make("halloween_funds", {"funds": ["EFA", "SPY"], "first_month": 3, "last_month": 3})
    assert isinstance(made, HalloweenFunds) and made.symbols == ["EFA", "SPY"] and made.months == (3,)
    d = s.describe()
    assert d["name"] == "halloween_funds" and d["symbols"] == FUNDS and d["params"] == s.params
    assert d["near_close_proxy"] is False and json.loads(json.dumps(d))["params"]["funds"] == FUNDS
    # no reads_history and no null_weights of its own: the fund runner's standard path and the time-shift twins
    assert getattr(s, "reads_history", False) is False and HalloweenFunds.null_weights is Strategy.null_weights
    assert s.null_weights(sessions_only(WINDOW), np.random.default_rng(0)) is None


def test_the_committed_card_is_what_the_build_assumes():
    m = CARD.meta
    assert (m["id"], m["strategy"], m["status"], m["family"], m["null"]) == \
        ("H044", "halloween_funds", "CARD", "calendar_behavioural", "shift")
    assert cards.gates_version(m) == "v2" and m["benchmarks"] == ["SPY", "EFA"] and float(m["t_hurdle"]) == 2.0
    assert m["params"] == {"funds": FUNDS, "first_month": 11, "last_month": 4}
    base = runner.make_strategy(CARD)
    assert isinstance(base, HalloweenFunds) and base.symbols == FUNDS and base.months == HalloweenFunds().months
    # the four neighbours, each built the way the runner builds them
    got = [(runner.make_strategy(CARD, nb["params"]).symbols, runner.make_strategy(CARD, nb["params"]).months)
           for nb in m["neighbors"]]
    assert got == [(FUNDS + ["EEM"], (11, 12, 1, 2, 3, 4)), (["SPY"], (11, 12, 1, 2, 3, 4)),
                   (FUNDS, (10, 11, 12, 1, 2, 3, 4)), (FUNDS, (11, 12, 1, 2, 3))]
    # G9's "plus 5": the card's baseline and four neighbours, and no smoke runs before registration
    assert h044_noise.CARD_TRIALS == 1 + len(m["neighbors"]) == 5 and not m.get("prior_trials")


@pytest.mark.parametrize("over, words", [
    ({"funds": []}, "empty"), ({"funds": ()}, "empty"), ({"funds": "SPY"}, "list or tuple"),
    ({"funds": None}, "list or tuple"), ({"funds": {"SPY": 1}}, "list or tuple"), ({"funds": {"SPY"}}, "list or tuple"),
    ({"funds": ["SPY", 1]}, "tickers"), ({"funds": ["SPY", None]}, "tickers"), ({"funds": [b"SPY"]}, "tickers"),
    ({"funds": ["SPY", ""]}, "tickers"), ({"funds": ["SPY", "  "]}, "tickers"),
    ({"funds": ["SPY", "EFA", "SPY"]}, "SPY more than once"), ({"funds": ("SPY", "SPY")}, "more than once"),
    ({"first_month": 0}, "first_month"), ({"first_month": 13}, "first_month"), ({"last_month": -1}, "last_month"),
    ({"first_month": 11.0}, "first_month"), ({"last_month": 4.5}, "last_month"), ({"first_month": "11"}, "first_month"),
    ({"first_month": None}, "first_month"), ({"first_month": True}, "first_month"), ({"last_month": False}, "last_month"),
    ({"last_month": np.bool_(True)}, "last_month"), ({"last_month": np.float64(4)}, "last_month"),
    ({"symbol": "SPY"}, "unknown parameters"), ({"months": [11, 12]}, "unknown parameters"),
])
def test_bad_params_raise_with_a_plain_message(over, words):
    with pytest.raises(ValueError, match=words) as exc:
        HalloweenFunds(**over)
    assert str(exc.value).startswith("halloween_funds: ")


def test_accepted_forms_are_kept_as_given_and_copied():
    given = ["QQQ", "SPY"]
    s = HalloweenFunds(funds=given, first_month=np.int64(10), last_month=np.int32(3))
    assert s.params["funds"] == given and s.params["funds"] is not given and type(s.params["first_month"]) is int
    given.append("IWM")                                 # changing the caller's list does not change the strategy
    assert s.symbols == ["QQQ", "SPY"] and s.months == (10, 11, 12, 1, 2, 3)
    t = HalloweenFunds(funds=("IWM",))
    assert t.params["funds"] == ("IWM",) and t.symbols == ["IWM"]
    assert HalloweenFunds(funds=[np.str_("SPY")]).symbols == ["SPY"]


def season_by_hand(first: int, last: int) -> set:
    """The card's words: months first to last inclusive, over the year end when first > last; one month when equal."""
    months, m = {first}, first
    while m != last:
        m = m % 12 + 1
        months.add(m)
    return months


@pytest.mark.parametrize("first, last", [(11, 4), (10, 4), (11, 3), (1, 12), (12, 1), (7, 7), (3, 9), (12, 12),
                                         (4, 11), (1, 1)])
@pytest.mark.parametrize("funds", [FUNDS, ["SPY"], FUNDS + ["EEM"]])
def test_weights_hold_one_nth_in_every_fund_in_season_and_nothing_else(first, last, funds):
    sess = cal.sessions("1999-06-01", "2004-03-31")
    s = HalloweenFunds(funds=funds, first_month=first, last_month=last)
    wn, wd = s.weights(sessions_only(sess))
    assert set(s.months) == season_by_hand(first, last) and len(s.months) == len(set(s.months))
    for w in (wn, wd):
        assert isinstance(w, pd.DataFrame) and w.index.equals(sess) and list(w.columns) == funds
    assert wn.equals(wd) and wn is not wd
    wn.iloc[0, 0] = 0.5                                 # two frames, not two names for one
    assert wd.iloc[0, 0] != 0.5
    want = np.array([1.0 / len(funds) if d.month in season_by_hand(first, last) else 0.0 for d in sess])
    for f in funds:
        assert np.array_equal(wd[f].to_numpy(), want)


def test_it_reads_the_sessions_and_nothing_else():
    p = made_up(FUNDS)
    s = HalloweenFunds()
    wn, wd = s.weights(p)
    bare_n, bare_d = s.weights(sessions_only(p.sessions))           # no price, volume or other series at all
    assert bare_n.equals(wn) and bare_d.equals(wd)
    blank = Panel(p.sessions, {k: v * np.nan for k, v in p.fields.items()}, {k: v * np.nan for k, v in p.aux.items()})
    assert s.weights(blank)[0].equals(wn)
    tz = sessions_only(pd.DatetimeIndex(p.sessions).tz_localize("America/New_York"))
    assert np.array_equal(s.weights(tz)[1].to_numpy(), wd.to_numpy())     # read by the wall date, never converted
    rep = leak.check(s, p.window("2001-08-27", "2021-12-31"))       # G0's scramble test
    assert rep["ok"] and rep["strict"] and not rep["failures"]


def test_on_made_up_prices_the_engine_charges_only_the_season_edges():
    """Every fund trades over the whole window (no weight zeroed), each season is one trade a fund, and costs are paid
    only where a weight changes: at the night of each season's first session (bought at the close before it) and at the
    night after its last (sold at the close of the last April session)."""
    s = HalloweenFunds()
    panel = made_up(FUNDS).window("2001-08-27", "2021-12-31")
    wn, wd = s.weights(panel)
    res = run_backtest(wn, wd, panel, CostModel())
    assert res.zeroed_weights == 0 and metrics.summarize(res, CostModel())["trades"] == 105
    held = s.in_season(panel.sessions)
    first_in = np.flatnonzero(np.diff(held.astype(int), prepend=0) == 1)
    first_out = np.flatnonzero(np.diff(held.astype(int), prepend=0) == -1)
    charged = np.flatnonzero(res.cost > 0)
    assert charged.tolist() == sorted([2 * i for i in first_in] + [2 * i for i in first_out])
    assert np.allclose(res.cost[charged], 5 * 0.2 * 1.5e-4)          # 1/5 in each of five funds at 1.5 bp a side
    assert np.allclose(run_backtest(wn, wd, panel, CostModel().scaled(2.0)).cost[charged], 5 * 0.2 * 3.0e-4)


def test_the_runner_takes_its_standard_path_and_the_neighbours_their_own_windows(monkeypatch):
    monkeypatch.setattr(runner, "build_panel", lambda symbols, *a, **k: made_up(symbols))
    base = runner.make_strategy(CARD)
    st, panel = runner.scored_panel(base, ["SPY", "EFA"], config.VALIDATION_END)
    assert st is base and panel.sessions[0] == ts("2001-08-27") and panel.sessions[-1] == ts("2021-12-31")
    assert len(panel.sessions) == 5120
    firsts = []
    for nb in CARD.meta["neighbors"]:
        s2, p2 = runner.neighbour_panel(st, panel, runner.make_strategy(CARD, nb["params"]), ["SPY", "EFA"],
                                        config.VALIDATION_END)
        firsts.append(str(p2.sessions[0].date()))
    assert firsts == ["2003-04-14", "1993-01-29", "2001-08-27", "2001-08-27"]


def test_stack3_registers_in_every_import_order():
    for first in ("qlab.strategies.stack3", "qlab.strategies.slate4", "qlab.strategies.incubator",
                  "qlab.research.h044_noise", "qlab.research.runner"):
        code = (f"import importlib; importlib.import_module('{first}');"
                "import qlab; from pathlib import Path;"
                f"assert Path(qlab.__file__).resolve().parents[1] == Path({str(ROOT)!r});"
                "from qlab.strategies import incubator as inc;"
                "assert inc.REGISTRY['halloween_funds'].__name__ == 'HalloweenFunds';"
                "assert 'cross_asset_stack' in inc.REGISTRY and 'ls_stock_stack' in inc.REGISTRY;"
                "assert inc.make('halloween_funds').symbols == ['SPY', 'DIA', 'QQQ', 'IWM', 'EFA']")
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=ROOT)
        assert r.returncode == 0, r.stderr


# =====================================================================================================================
# 2. Chance rules, against a slow copy written from the contract's words
# =====================================================================================================================
def chance_by_hand(sess, funds, c):
    """Section 2's words, one session at a time: twelve-month blocks running November to October, block 0 starting with
    the first November that has a session; one offset a block with a session, rng.integers(0, 7) from
    default_rng([44, c]) in block order; block months o to o + 5 held (0 = November ... 11 = October); nothing else."""
    sess = list(pd.DatetimeIndex(sess))
    novembers = [d for d in sess if d.month == 11]
    held = []
    if novembers:
        y0 = min(d.year for d in novembers)
        start = dt.date(y0, 11, 1)

        def block(d):
            if d.date() < start:
                return None
            return (d.year - y0) - (0 if d.month >= 11 else 1)

        def month_in_block(d):
            return (d.month - 11) % 12

        rng = np.random.default_rng([44, c])
        offsets = {}
        for b in sorted({block(d) for d in sess if block(d) is not None}):
            offsets[b] = int(rng.integers(0, 7))
        for d in sess:
            b = block(d)
            held.append(b is not None and offsets[b] <= month_in_block(d) <= offsets[b] + 5)
    else:
        offsets = {}
        held = [False] * len(sess)
    w = np.array([1.0 / len(funds) if h else 0.0 for h in held])
    frame = pd.DataFrame({f: w for f in funds}, index=pd.DatetimeIndex(sess))
    return frame, offsets


@pytest.mark.parametrize("start, end", [("2001-08-27", "2021-12-31"),      # the card's window
                                        ("2001-11-01", "2003-05-15"),      # starts on a November session
                                        ("2001-12-03", "2004-02-27"),      # its first November is 2002's
                                        ("1993-01-29", "1995-06-30"),      # SPY's window: starts in season
                                        ("2005-01-03", "2005-10-31")])     # no November at all
def test_chance_weights_are_the_contracts_words(start, end):
    sess = cal.sessions(start, end)
    for c in range(25):
        wn, wd = h044_noise.chance_weights(sessions_only(sess), FUNDS, c)
        want, offsets = chance_by_hand(sess, FUNDS, c)
        assert wn.equals(wd) and wn is not wd and list(wn.columns) == FUNDS and wn.index.equals(sess)
        assert np.array_equal(wd.to_numpy(), want.to_numpy()), (start, c)
        assert h044_noise.chance_offsets(sess, c) == offsets


def test_on_the_cards_window_each_block_holds_six_whole_months_and_nothing_before_the_first_november():
    p = sessions_only(WINDOW)
    seen_offsets = set()
    for c in range(60):
        offsets = h044_noise.chance_offsets(WINDOW, c)
        assert list(offsets) == list(range(21))          # Nov 2001 to Oct 2002, ..., Nov 2021 (cut at 2021-12-31)
        rng = np.random.default_rng([44, c])
        assert list(offsets.values()) == [int(rng.integers(0, 7)) for _ in range(21)]
        seen_offsets |= set(offsets.values())
        wn, wd = h044_noise.chance_weights(p, FUNDS, c)
        held = wd["SPY"].to_numpy() > 0
        assert not held[WINDOW < ts("2001-11-01")].any()
        assert set(np.unique(wd.to_numpy())) <= {0.0, 0.2}
        for b, o in offsets.items():
            start, stop = ts(f"{2001 + b}-11-01"), ts(f"{2002 + b}-11-01")
            inside = (WINDOW >= start) & (WINDOW < stop)
            months = {(d.month - 11) % 12 for d in WINDOW[inside & held]}
            if b < 20:
                assert months == set(range(o, o + 6)), (c, b)
            else:                                       # the cut block: only November and December 2021 exist
                assert months == set(range(o, o + 6)) & {0, 1}, (c, b)
        # the chance rule never holds the window's first session: no first night without a previous close
        assert not held[0]
    assert seen_offsets == set(range(7))


def test_offsets_are_one_draw_a_block_with_a_session_in_block_order():
    # a panel with a gap of more than a year: the block with no session draws nothing
    sess = cal.sessions("2001-11-01", "2002-10-31").append(cal.sessions("2003-11-03", "2004-12-31"))
    for c in range(10):
        got = h044_noise.chance_offsets(sess, c)
        rng = np.random.default_rng([44, c])
        assert list(got) == [0, 2, 3] and list(got.values()) == [int(rng.integers(0, 7)) for _ in range(3)]
        wn, wd = h044_noise.chance_weights(sessions_only(sess), ["SPY", "EFA"], c)
        assert np.array_equal(wd.to_numpy(), chance_by_hand(sess, ["SPY", "EFA"], c)[0].to_numpy())
        assert set(np.unique(wd.to_numpy())) <= {0.0, 0.5}
    assert h044_noise.chance_offsets(sess, 1) != h044_noise.chance_offsets(sess, 2)
    with pytest.raises(ValueError):
        h044_noise.chance_weights(sessions_only(sess), [], 0)
    for bad in (-1, 1.0, True, "3"):
        with pytest.raises(ValueError):
            h044_noise.chance_offsets(sess, bad)


# =====================================================================================================================
# 3. The noise test, end to end on made-up markets
# =====================================================================================================================
FAMILY = [("H101", "calendar_behavioural", "baseline", {"sr_daily": 0.01}),
          ("H101", "calendar_behavioural", "neighbour", {"sr_daily": 0.03}),
          ("H102", "calendar_behavioural", "baseline", {"sr_daily": -0.02}),
          ("H103", "calendar_behavioural", "smoke", {"note": "a trial without a Sharpe ratio still counts"}),
          ("H102", "calendar_behavioural", "lockbox", {"sr_daily": 0.5}),            # never counted
          ("H201", "trend_following", "baseline", {"sr_daily": 0.04}),
          ("H202", "carry", "baseline", {"sr_daily": 0.02})]
SHARPES, N_FAMILY, N_LAB = [0.01, 0.03, -0.02], 4 + 5, 6 + 5


def add_trials(rows):
    con = ledger.connect()
    for hyp, family, kind, m in rows:
        ledger.record_trial(con, hyp_id=hyp, family=family, kind=kind, label=kind, strategy="s", params={},
                            data_until="2021-12-31", data_fingerprint="x", code_sha="x", card_sha="x", metrics=m)
    con.close()


@pytest.fixture()
def lab(tmp_path, monkeypatch):
    """A temporary ledger holding FAMILY and a temporary research folder, the committed card H044, committed code, and a
    made-up market (lab.market(planted) switches it)."""
    for name in ("VAR", "LOGS", "REPORTS"):              # ledger.connect() makes these folders: keep them here
        monkeypatch.setattr(config, name, tmp_path / "home" / name.lower())
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda names: "fp-made-up")
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    state = SimpleNamespace(card=CARD, built=[], tmp=tmp_path, out=tmp_path / "reports")

    def find(hyp_id):
        if hyp_id != "H044":
            raise KeyError(hyp_id)
        return state.card

    monkeypatch.setattr(cards, "find", find)

    def market(planted=None):
        def build(symbols, *a, **k):
            state.built.append(tuple(sorted(symbols)))
            return made_up(symbols, planted)
        monkeypatch.setattr(runner, "build_panel", build)

    state.market = market
    market()
    add_trials(FAMILY)
    return state


def verdicts(tmp):
    con = sqlite3.connect(tmp / "lab.db")
    try:
        return (con.execute("SELECT hyp_id, stage, verdict, gates FROM verdicts").fetchall(),
                con.execute("SELECT COUNT(*) FROM trials").fetchone()[0])
    finally:
        con.close()


def expected_gates(panel, c, n_twins):
    """The six gates of chance rule c by the contract's own numbers, computed here without the runner or gates.py."""
    wn, wd = h044_noise.chance_weights(panel, FUNDS, c)
    costs = CostModel()
    res = run_backtest(wn, wd, panel, costs)
    m = metrics.summarize(res, costs)
    x = res.daily_excess.to_numpy()
    p = stats.shift_twins(res.W, res.X, res.cost, n=n_twins, seed=3)["p_value"]
    stress = run_backtest(wn, wd, panel, costs.scaled(2.0)).daily_excess.mean()
    dev = res.slice(None, "2015-12-31").daily_excess.mean()
    val = res.slice("2016-01-01", "2021-12-31").daily_excess.mean()
    top = m["top_year_share_of_pnl"]
    return {"G1": m["trades"] >= 60 and m["years"] >= 10, "G2": m["mean_excess_annual"] > 0, "G3": p <= 0.05,
            "G4": stress > 0,
            "G5": dev > 0 and val > 0 and m["share_positive_years"] >= 0.55 and np.isfinite(top) and top <= 0.40,
            "G9": stats.dsr(x, N_FAMILY, SHARPES) >= 0.95}


def test_constants_and_report_names():
    assert (h044_noise.HYP_ID, h044_noise.STAGE, h044_noise.NAME, h044_noise.CARD_ID) == \
        ("NOISE-H044", "noise_test", "noise_test_h044", "H044")
    assert (h044_noise.N_RULES, h044_noise.N_TWINS, h044_noise.LIMIT) == (200, 2000, 0.05)
    assert h044_noise.NAME == runner.H044_NOISE_REPORT and h044_noise.STRATEGY == runner.H044_STRATEGY == \
        HalloweenFunds.name
    assert h044_noise.READ == tuple(SIX) and h044_noise.GATES_VERSION == "v2" and h044_noise.TWIN_SEED == 3
    assert h044_noise.report_name(200, 2000) == "noise_test_h044"
    assert h044_noise.report_name(7, 2000) == "noise_test_h044_n7_t2000"
    assert h044_noise.report_name(200, 50) == "noise_test_h044_n200_t50"
    import inspect
    params = inspect.signature(h044_noise.run).parameters
    assert list(params)[:4] == ["n", "n_twins", "record", "out_dir"]
    assert [params[k].default for k in ("n", "n_twins", "record", "out_dir")] == [200, 2000, True, None]
    assert list(inspect.signature(h044_noise.chance_weights).parameters) == ["panel", "funds", "c"]


@pytest.mark.parametrize("planted", [None, 0])
def test_each_chance_rule_is_judged_by_the_lab_gates_under_v2(lab, monkeypatch, planted):
    lab.market(planted)
    calls, twins = [], []
    real_gates, real_twins = gates.pre_lockbox_funds, stats.shift_twins

    def spy_gates(ev, t_hurdle, **kw):
        out = real_gates(ev, t_hurdle, **kw)
        calls.append((kw, {g["gate"]: g["passed"] for g in out}))
        return out

    def spy_twins(W, X, cost, n=2000, seed=3, **kw):
        twins.append((n, seed))
        return real_twins(W, X, cost, n=n, seed=seed, **kw)

    monkeypatch.setattr(gates, "pre_lockbox_funds", spy_gates)
    monkeypatch.setattr(stats, "shift_twins", spy_twins)
    out = h044_noise.run(n=3, n_twins=40, record=False, out_dir=lab.out, verbose=False)
    assert [kw for kw, _ in calls] == [{"gates_version": "v2"}] * 3 and twins == [(40, 3)] * 3
    panel = made_up(FUNDS, planted).window("2001-08-27", "2021-12-31")
    for row, (_, judged) in zip(out["rows"], calls):
        assert set(row["gates"]) == set(SIX) and row["gates"] == {g: judged[g] is True for g in SIX}
        assert row["gates"] == expected_gates(panel, row["c"], 40), row["c"]
        assert row["passed_all"] == all(row["gates"].values()) and row["zeroed_weights"] == 0
        assert "gate_values" not in row                    # Amendment 2 item 2: passes only
    assert out["g9_family"]["n_family"] == 9            # G9 counted with the family's 4 trials plus the card's 5
    if planted == 0:                                   # the positive control: the rule with the planted edge passes all six
        assert out["rows"][0]["passed_all"] is True
    assert out["passed_all"] == sum(r["passed_all"] for r in out["rows"])
    assert out["share_all"] == out["false_pass_rate"] == out["passed_all"] / 3
    assert out["ok"] == (out["share_all"] <= 0.05)
    for g in SIX:
        assert out["share_by_gate"][g] == out["pass_rate_by_gate"][g] == sum(r["gates"][g] for r in out["rows"]) / 3


def test_a_trial_setting_writes_its_own_name_and_never_to_the_ledger(lab):
    out = h044_noise.run(n=3, n_twins=40, out_dir=lab.out, verbose=False)        # record defaults to True
    assert not out["official"] and out["name"] == "noise_test_h044_n3_t40" and out["n"] == 3 and out["n_twins"] == 40
    for suffix in (".json", ".md"):
        assert (lab.out / f"noise_test_h044_n3_t40{suffix}").exists()
        assert not (lab.out / f"noise_test_h044{suffix}").exists()
    assert "Not the official run" in (lab.out / "noise_test_h044_n3_t40.md").read_text()
    assert verdicts(lab.tmp) == ([], len(FAMILY))
    rep = json.loads((lab.out / "noise_test_h044_n3_t40.json").read_text())
    want = {"n", "n_twins", "share_by_gate", "passed_all", "share_all", "limit", "ok", "official", "run_at",
            "code_sha", "data_fingerprint", "name", "rows"}
    assert want <= set(rep) and rep["code_sha"] == "abc1234" and rep["data_fingerprint"] == "fp-made-up"
    assert rep["limit"] == 0.05 and rep["window"] == {"first": "2001-08-27", "last": "2021-12-31", "sessions": 5120}
    # a row holds its rule, its gate passes and what its gate rows show; nothing else of it
    for row in rep["rows"]:
        assert set(row) == {"c", "seed", "offsets", "gates", "passed_all", "zeroed_weights", "seconds"}   # Amendment 2
        assert row["seed"] == [44, row["c"]] and len(row["offsets"]) == 21


@pytest.mark.parametrize("planted, verdict", [(None, "PASS"), (0, "FAIL")])
def test_the_official_setting_in_miniature_records_one_verdict_row(lab, monkeypatch, planted, verdict):
    lab.market(planted)
    monkeypatch.setattr(h044_noise, "N_RULES", 3)
    monkeypatch.setattr(h044_noise, "N_TWINS", 40)
    scored = []
    real = h044_noise.score_rule
    monkeypatch.setattr(h044_noise, "score_rule", lambda c, ctx: scored.append(c) or real(c, ctx))
    out = h044_noise.run(n=3, n_twins=40, verbose=False)          # out_dir: research/reports, as the command
    reports = lab.tmp / "research" / "reports"
    assert out["official"] and out["name"] == "noise_test_h044" and scored == [0, 1, 2]
    assert out["ok"] is (verdict == "PASS")
    got, trials = verdicts(lab.tmp)
    assert trials == len(FAMILY) and len(got) == 1                 # a verdict row, never a trial
    assert got[0][:3] == ("NOISE-H044", "noise_test", verdict)
    summary = json.loads(got[0][3])[0]
    assert summary["passed_all"] == out["passed_all"] and "rows" not in summary and summary["official"] is True
    assert (reports / "noise_test_h044.json").exists() and "Not the official" not in \
        (reports / "noise_test_h044.md").read_text()
    # the counted run's guard reads this very file
    guard_card = cards.Card(lab.tmp / "c.md", {"id": "H044", "strategy": "halloween_funds"}, "")
    if verdict == "PASS":
        runner.check_h044_noise(guard_card)
    else:
        with pytest.raises(PipelineError, match="has not passed"):
            runner.check_h044_noise(guard_card)
    # a second run reuses the saved rules and records nothing new
    again = h044_noise.run(n=3, n_twins=40, verbose=False)
    assert scored == [0, 1, 2] and again["rows"] == out["rows"] and len(verdicts(lab.tmp)[0]) == 1
    # saved rules of another commit are refused, never mixed
    monkeypatch.setattr(cards, "code_sha", lambda: "def5678")
    with pytest.raises(PipelineError, match="another code commit"):
        h044_noise.run(n=3, n_twins=40, verbose=False)


def test_the_official_setting_without_record_writes_no_verdict(lab, monkeypatch):
    monkeypatch.setattr(h044_noise, "N_RULES", 2)
    monkeypatch.setattr(h044_noise, "N_TWINS", 30)
    out = h044_noise.run(n=2, n_twins=30, record=False, out_dir=lab.out, verbose=False)
    # card H044 Amendment 1 item 5: the official setting without recording is not official, and never writes the
    # file the counted run waits for
    assert not out["official"] and out["name"] == "noise_test_h044_unrecorded"
    assert not (lab.out / "noise_test_h044.json").exists() and verdicts(lab.tmp) == ([], len(FAMILY))


def test_the_setup_is_the_cards_own(lab, monkeypatch):
    seen = {}
    real_make, real_scored, real_eval = runner.make_strategy, runner.scored_panel, runner.evaluate

    def make(card, override=None):
        seen["card"] = (card.id, override)
        return real_make(card, override)

    def scored(strategy, benchmarks, end, **kw):
        seen["scored"] = (strategy.name, list(benchmarks), end, kw)
        return real_scored(strategy, benchmarks, end, **kw)

    def evaluate(strategy, panel, benchmarks, null_kind, costs, full=True):
        seen.setdefault("evaluate", []).append((type(strategy).__name__, null_kind, costs, full))
        return real_eval(strategy, panel, benchmarks, null_kind, costs, full=full)

    monkeypatch.setattr(runner, "make_strategy", make)
    monkeypatch.setattr(runner, "scored_panel", scored)
    monkeypatch.setattr(runner, "evaluate", evaluate)
    names = []
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda n: names.append(list(n)) or "fp-made-up")
    out = h044_noise.run(n=2, n_twins=30, record=False, out_dir=lab.out, verbose=False)
    assert seen["card"] == ("H044", None) and seen["scored"] == ("halloween_funds", ["SPY", "EFA"], "2021-12-31", {})
    assert seen["evaluate"] == [("ChanceRule", "shift", CostModel(), False)] * 2
    assert names == [["DIA", "EFA", "IWM", "QQQ", "SPY", "VIX", "^IRX"]]          # as run_prelock fingerprints the card
    assert lab.built == [("DIA", "EFA", "IWM", "QQQ", "SPY")]
    assert out["funds"] == FUNDS and out["benchmarks"] == ["SPY", "EFA"] and out["t_hurdle"] == 2.0


def test_g9_reads_the_cards_family_from_the_ledger_read_only(lab, tmp_path, monkeypatch):
    before = (tmp_path / "lab.db").read_bytes()
    fam = h044_noise.family_trials("calendar_behavioural")
    assert (fam.sharpes, fam.trials, fam.lab_trials, fam.n_family, fam.n_lab) == (SHARPES, 4, 6, N_FAMILY, N_LAB)
    out = h044_noise.run(n=2, n_twins=30, record=False, out_dir=lab.out, verbose=False)
    g9 = out["g9_family"]
    assert (g9["family"], g9["trials_in_ledger"], g9["with_sr_daily"], g9["card_trials"], g9["n_family"],
            g9["n_lab"]) == ("calendar_behavioural", 4, 3, 5, N_FAMILY, N_LAB)
    assert (tmp_path / "lab.db").read_bytes() == before                       # read, never written
    # no ledger at all, or one with no trial table: read as no trial, and nothing is created
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "none" / "lab.db")
    none = h044_noise.family_trials("calendar_behavioural")
    assert (none.sharpes, none.n_family, none.n_lab) == ([], 5, 5) and not (tmp_path / "none").exists()
    sqlite3.connect(tmp_path / "empty.db").close()
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "empty.db")
    assert h044_noise.family_trials("calendar_behavioural").n_family == 5


def test_refusals_come_before_any_work(lab, monkeypatch):
    def refused(match, **kw):
        lab.built.clear()
        with pytest.raises(PipelineError, match=match):
            h044_noise.run(out_dir=lab.out, verbose=False, **kw)
        assert lab.built == [] and not lab.out.exists()
        assert verdicts(lab.tmp) == ([], len(FAMILY))

    for bad in ({"n": 0}, {"n_twins": 0}, {"n": True}, {"n": 2.0}):
        refused("whole number", **{"n": 2, "n_twins": 30, **bad})
    # always: the card in CARD status, a halloween_funds card, a card at all
    lab.card = cards.Card(CARD.path, {**CARD.meta, "status": "INSUFFICIENT_DATA"}, CARD.body)
    refused("CARD status", n=2, n_twins=30, record=False)
    lab.card = cards.Card(CARD.path, {**CARD.meta, "strategy": "random_windows"}, CARD.body)
    refused("halloween_funds", n=2, n_twins=30, record=False)
    monkeypatch.setattr(cards, "find", lambda hyp_id: (_ for _ in ()).throw(KeyError(hyp_id)))
    refused("no card H044", n=2, n_twins=30, record=False)


def test_a_run_that_would_record_refuses_uncommitted_code_or_card_and_a_ledger_that_is_not_the_labs(lab, monkeypatch):
    monkeypatch.setattr(h044_noise, "N_RULES", 2)
    monkeypatch.setattr(h044_noise, "N_TWINS", 30)

    def refused(match):
        lab.built.clear()
        with pytest.raises(PipelineError, match=match):
            h044_noise.run(n=2, n_twins=30, out_dir=lab.out, verbose=False)
        assert lab.built == [] and not lab.out.exists()

    for sha in ("abc1234-dirty", "nogit"):
        monkeypatch.setattr(cards, "code_sha", lambda sha=sha: sha)
        refused("uncommitted")
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    monkeypatch.setattr(cards, "is_committed", lambda path: False)
    refused("commit the card")
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(config, "DB_PATH", lab.tmp / "elsewhere" / "lab.db")
    refused("does not exist")
    assert not (lab.tmp / "elsewhere").exists()
    (lab.tmp / "elsewhere").mkdir()
    con = ledger.connect()                                   # a new ledger, with no trial in it
    con.close()
    refused("holds no earlier trial")
    # the same conditions do not stop a run that records nothing (a trial setting)
    for sha in ("abc1234-dirty",):
        monkeypatch.setattr(cards, "code_sha", lambda sha=sha: sha)
        monkeypatch.setattr(cards, "is_committed", lambda path: False)
        out = h044_noise.run(n=2, n_twins=20, out_dir=lab.out, verbose=False)
        assert not out["official"] and out["code_sha"] == "abc1234-dirty"


def test_a_stopped_run_resumes_where_it_stopped_and_never_mixes(lab, monkeypatch):
    scored = []
    real = h044_noise.score_rule
    monkeypatch.setattr(h044_noise, "score_rule", lambda c, ctx: scored.append(c) or real(c, ctx))
    first = h044_noise.run(n=3, n_twins=30, out_dir=lab.out, verbose=False)
    parts = lab.out / "noise_test_h044_n3_t30_runs"
    assert sorted(p.name for p in parts.iterdir()) == ["rule_000.json", "rule_001.json", "rule_002.json"]
    (parts / "rule_001.json").unlink()
    second = h044_noise.run(n=3, n_twins=30, out_dir=lab.out, verbose=False)
    def timeless(rows):                                 # 'seconds' is wall-clock time (the review's SHOULD FIX 4)
        return [{k: v for k, v in r.items() if k != "seconds"} for r in rows]
    assert scored == [0, 1, 2, 1] and timeless(second["rows"]) == timeless(first["rows"])
    # a new trial in the card's family changes G9's inputs: the saved rules are refused
    add_trials([("H104", "calendar_behavioural", "baseline", {"sr_daily": 0.02})])
    with pytest.raises(PipelineError, match="ledger family"):
        h044_noise.run(n=3, n_twins=30, out_dir=lab.out, verbose=False)
    # uncommitted code neither reuses nor saves a rule
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234-dirty")
    scored.clear()
    h044_noise.run(n=2, n_twins=30, out_dir=lab.out / "dirty", verbose=False)
    h044_noise.run(n=2, n_twins=30, out_dir=lab.out / "dirty", verbose=False)
    assert scored == [0, 1, 0, 1] and not (lab.out / "dirty" / "noise_test_h044_n2_t30_runs").exists()


def test_the_page_says_what_was_run(lab, monkeypatch):
    lab.market(0)
    out = h044_noise.run(n=3, n_twins=30, record=False, out_dir=lab.out, verbose=True)
    page = (lab.out / "noise_test_h044_n3_t30.md").read_text()
    assert page.startswith("# The noise test of card H044 (gates v2)") and "PAPER research" in page
    assert f"**{out['passed_all']} of 3 chance rules passed all six gates read" in page
    assert "NOT ok: the counted run does not happen" in page and "default_rng([44, c])" in page
    assert "4 earlier trials in the ledger plus the card's 5 = 9" in page
    for g in SIX:
        assert f"| {g} " in page
    assert "| 0 | 4 0 5 1 4 2 0 6 3 1 6 6 0 1 0 2 2 4 5 4 3 | G1, G2, G3, G4, G5, G9 (all six) |" in page


# =====================================================================================================================
# 4. The command
# =====================================================================================================================
def test_the_command_wiring_and_every_other_noise_test_unchanged(monkeypatch, capsys):
    from qlab import cli
    got = []

    def fake_run(n):
        got.append(n)
        return {"name": h044_noise.report_name(n, 2000), "official": n == 200, "ok": n != 13, "n": n,
                "rows": [{"c": 0}]}

    monkeypatch.setattr(h044_noise, "run", fake_run)
    assert cli.main(["noise-test", "--h044"]) == 0 and got == [200]
    printed = capsys.readouterr().out
    assert "report: research/reports/noise_test_h044.md" in printed and '"rows"' not in printed
    assert "trial setting" not in printed
    assert cli.main(["noise-test", "--h044", "--n", "7"]) == 0 and got == [200, 7]
    assert "noise_test_h044_n7_t2000.md (a trial setting" in capsys.readouterr().out
    assert cli.main(["noise-test", "--h044", "--n", "13"]) == 1                       # not ok
    assert cli.main(["noise-test", "--h044", "--stocks"]) == 2
    assert cli.main(["noise-test", "--h044", "--twins", "5"]) == 2 and got == [200, 7, 13]
    monkeypatch.setattr(h044_noise, "run", lambda n: (_ for _ in ()).throw(PipelineError("no card H044")))
    assert cli.main(["noise-test", "--h044"]) == 1 and "refused: no card H044" in capsys.readouterr().out
    seen = []
    monkeypatch.setattr(cli, "cmd_noise", lambda args: seen.append("v1 fund test") or 0)
    monkeypatch.setattr(stack_noise, "run", lambda n: seen.append(("stacks", n)) or
                        {"name": "noise_test_stacks_v2", "official": True, "ok": True, "rows": []})
    monkeypatch.setattr(ls_noise, "run", lambda n: seen.append(("ls-stacks", n)) or
                        {"name": "noise_test_ls_stacks_v2", "official": True, "ok": True, "rows": []})
    assert cli.main(["noise-test"]) == 0 and cli.main(["noise-test", "--stacks"]) == 0
    assert cli.main(["noise-test", "--ls-stacks"]) == 0
    assert seen == ["v1 fund test", ("stacks", 200), ("ls-stacks", 200)]


# =====================================================================================================================
# 5. The counted run waits for the noise test
# =====================================================================================================================
def test_check_h044_noise_reads_ok_and_official(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    card = cards.Card(tmp_path / "c.md", {"id": "H044", "strategy": "halloween_funds"}, "")
    other = cards.Card(tmp_path / "d.md", {"id": "H999", "strategy": "random_windows"}, "")
    runner.check_h044_noise(other)                      # any other card: untouched, no report needed
    with pytest.raises(PipelineError, match=r"research/reports/noise_test_h044\.json has no result"):
        runner.check_h044_noise(card)
    reports = tmp_path / "research" / "reports"
    reports.mkdir(parents=True)
    path = reports / "noise_test_h044.json"
    for bad in ({"ok": False, "official": True}, {"ok": True, "official": False}, {"official": True},
                {"ok": "true", "official": True}, {"ok": 1}, [True]):
        path.write_text(json.dumps(bad))
        with pytest.raises(PipelineError, match=r"has not passed: research/reports/noise_test_h044\.json says ok"):
            runner.check_h044_noise(card)
    path.write_text("not json")
    with pytest.raises(PipelineError, match="has no result"):
        runner.check_h044_noise(card)
    for good in ({"ok": True, "official": True}, {"ok": True}):          # official not false
        path.write_text(json.dumps(good))
        runner.check_h044_noise(card)


@pytest.fixture()
def counted(tmp_path, monkeypatch):
    """The fund runner's sandbox (as tests/test_gates_v2.py's fund_lab): a temporary lab folder, ledger and research
    folder, card H044 as committed (a copy in the temporary folder), every commit check passing, made-up prices, fewer
    twins."""
    monkeypatch.setattr(config, "ROOT", tmp_path)
    for name in ("VAR", "LOGS", "REPORTS"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "var" / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    monkeypatch.setattr(runner, "build_panel", lambda symbols, *a, **k: made_up(symbols))
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 100)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    path = tmp_path / "H044.md"
    path.write_text(CARD.path.read_text())
    made = {"H044": cards.Card(path, dict(CARD.meta), CARD.body)}
    monkeypatch.setattr(cards, "find", lambda hyp_id: made[hyp_id])
    reports = tmp_path / "research" / "reports"

    def v2_in_force():
        reports.mkdir(parents=True, exist_ok=True)
        for name in runner.V2_NOISE_REPORTS:
            (reports / f"{name}.json").write_text(json.dumps({"ok": True, "official": True}))

    def h044(rep):
        reports.mkdir(parents=True, exist_ok=True)
        (reports / "noise_test_h044.json").write_text(rep if isinstance(rep, str) else json.dumps(rep))

    return SimpleNamespace(tmp=tmp_path, made=made, reports=reports, v2=v2_in_force, h044=h044, path=path)


def nothing_recorded(lab_):
    return not (lab_.tmp / "var" / "lab.db").exists() and not (lab_.reports / "H044").exists()


def test_the_counted_run_waits_for_the_cards_noise_test(counted):
    with pytest.raises(PipelineError, match="gates v2 is not in force"):        # check_v2_in_force comes first
        runner.run_prelock("H044")
    assert nothing_recorded(counted)
    counted.v2()
    with pytest.raises(PipelineError, match=r"H044: the counted run waits for the card's noise test, and "
                                            r"research/reports/noise_test_h044\.json has no result"):
        runner.run_prelock("H044")
    assert nothing_recorded(counted)
    for bad in ({"ok": False, "official": True}, {"ok": True, "official": False}, {"official": True}, "{"):
        counted.h044(bad)
        with pytest.raises(PipelineError, match=r"noise_test_h044\.json"):
            runner.run_prelock("H044")
        assert nothing_recorded(counted)
    counted.h044({"ok": True, "official": True, "name": "noise_test_h044"})
    rep = runner.run_prelock("H044")                     # made-up prices: the card runs once its test has passed
    ev = rep["evidence"]
    assert rep["gates_version"] == "v2" and rep["data"]["first"] == "2001-08-27" and rep["data"]["last"] == "2021-12-31"
    assert ev["zeroed_weights"] == 0 and ev["metrics"]["trades"] == 105 and ev["leak"]["ok"] is True
    assert [n["years"] for n in ev["neighbours"]] == [round(4714 / 252, 2), round(7285 / 252, 2),
                                                      round(5120 / 252, 2), round(5120 / 252, 2)]
    con = sqlite3.connect(counted.tmp / "var" / "lab.db")
    try:
        kinds = [r[0] for r in con.execute("SELECT kind FROM trials WHERE hyp_id='H044' ORDER BY id")]
        fams = {r[0] for r in con.execute("SELECT family FROM trials WHERE hyp_id='H044'")}
    finally:
        con.close()
    assert kinds == ["baseline"] + ["neighbour"] * 4 and fams == {"calendar_behavioural"}     # its 5 trials


def test_every_other_card_runs_as_before_without_the_report(counted, monkeypatch):
    # a made-up card for other rules: loop v2's refusal of new cards is tested in test_budget_build.py
    monkeypatch.setattr(runner, "check_budget", lambda card, rerun=False: None)
    for hyp_id, extra in (("H961", {}), ("H962", {"gates": "v2"})):
        p = counted.tmp / f"{hyp_id}.md"
        p.write_text(f"---\nid: {hyp_id}\n---\nmade up for a test\n")
        counted.made[hyp_id] = cards.Card(p, {"id": hyp_id, "title": "made up", "family": "test_family",
                                              "status": "CARD", "novelty": "none", "strategy": "random_windows",
                                              "params": {"symbol": "SPY", "k": 4, "seed": 123}, "null": "shift",
                                              "t_hurdle": 3.0, **extra}, "body")
    counted.v2()
    assert not (counted.reports / "noise_test_h044.json").exists()
    for hyp_id in ("H961", "H962"):
        assert runner.run_prelock(hyp_id)["id"] == hyp_id


# =====================================================================================================================
# 6. The stored data: dates, opens and closes present, weights and runs counted from weights (section 4)
# =====================================================================================================================
STORED = [config.CACHE / "daily" / f"{s}.csv.gz" for s in FIRST]
needs_stored = pytest.mark.skipif(not all(f.exists() for f in STORED),
                                  reason="no stored fund files on this machine (data/cache)")


@pytest.fixture(scope="module")
def stored():
    """The card's baseline and window on the stored data, through the runner, read-only. Only sessions, the presence of
    opens and closes, and weights are read from it."""
    base = runner.make_strategy(CARD)
    st, panel = runner.scored_panel(base, list(CARD.meta["benchmarks"]), config.VALIDATION_END)
    return st, panel


def zeroed_from_presence(panel: Panel, wn: pd.DataFrame, wd: pd.DataFrame) -> tuple[int, list]:
    """The engine's zeroed weights, from the presence of opens and closes only: a held night needs the previous close
    and the open, a held day the open and the close."""
    o, c = panel.fields["o"][list(wn.columns)], panel.fields["c"][list(wn.columns)]
    night_ok = (c.shift(1).notna() & o.notna()).to_numpy(copy=True)
    night_ok[0] = False                                 # the window's first night has no previous close in it
    day_ok = (o.notna() & c.notna()).to_numpy()
    bad = ((wn.to_numpy() > 0) & ~night_ok) | ((wd.to_numpy() > 0) & ~day_ok)
    count = int(((wn.to_numpy() > 0) & ~night_ok).sum() + ((wd.to_numpy() > 0) & ~day_ok).sum())
    return count, sorted({str(panel.sessions[i].date()) for i in np.flatnonzero(bad.any(axis=1))})


@needs_stored
def test_the_cards_calendar_on_the_stored_data(stored):
    st, panel = stored
    s = panel.sessions
    assert (str(s[0].date()), str(s[-1].date()), len(s)) == ("2001-08-27", "2021-12-31", 5120)
    wn, wd = st.weights(panel)
    held = wd["SPY"].to_numpy() > 0
    assert int(held.sum()) == 2512 and (wn.to_numpy() == wd.to_numpy()).all()
    assert str(s[held][0].date()) == "2001-11-01" and not held[s.get_loc(ts("2001-10-31"))]
    oct_2012 = s[(s.year == 2012) & (s.month == 10)]
    assert oct_2012.max() == ts("2012-10-31") and ts("2012-10-29") not in s and ts("2012-10-30") not in s
    assert held[s.get_loc(ts("2021-04-30"))] and not held[s.get_loc(ts("2021-05-03"))]
    assert s[s.get_loc(ts("2021-04-30")) + 1] == ts("2021-05-03") and not held[s.get_loc(ts("2021-10-29"))]
    late = (s >= ts("2021-11-01")) & (s <= ts("2021-12-31"))
    assert held[late].all() and held[s.get_loc(ts("2021-12-31"))]
    trades = {f: runs(interleave(wn, wd, f)) for f in st.symbols}
    assert trades == {f: 21 for f in FUNDS} and sum(trades.values()) == 105
    starts = np.flatnonzero(np.diff(held.astype(int), prepend=0) == 1)
    ends = np.flatnonzero(np.diff(held.astype(int), append=0) == -1)
    entries = [str(s[i - 1].date()) for i in starts]                 # bought at the close before the first held night
    exits = [str(s[i].date()) for i in ends if i < len(s) - 1]        # sold at the close of the last held session
    assert (len(entries), entries[0], entries[-1]) == (21, "2001-10-31", "2021-10-29") and "2012-10-31" in entries
    assert (len(exits), exits[0], exits[-1]) == (20, "2002-04-30", "2021-04-30")
    assert panel.fields["c"][FUNDS].notna().all().all() and panel.fields["o"][FUNDS].notna().all().all()
    assert zeroed_from_presence(panel, wn, wd) == (0, [])


@needs_stored
def test_the_neighbour_windows_on_the_stored_data(stored):
    """By the runner's rule each neighbour is scored on its own window. The two that start inside the season (EEM added,
    SPY only) hold their first session, whose night has no previous close in their window: the engine zeroes that one
    night per fund (research/CONVENTIONS.md, "The first session"), and nothing else."""
    st, panel = stored
    got = []
    for nb in CARD.meta["neighbors"]:
        s2, p2 = runner.neighbour_panel(st, panel, runner.make_strategy(CARD, nb["params"]), ["SPY", "EFA"],
                                        config.VALIDATION_END)
        wn, wd = s2.weights(p2)
        got.append((str(p2.sessions[0].date()), str(p2.sessions[-1].date()), zeroed_from_presence(p2, wn, wd)))
    assert got == [("2003-04-14", "2021-12-31", (6, ["2003-04-14"])), ("1993-01-29", "2021-12-31", (1, ["1993-01-29"])),
                   ("2001-08-27", "2021-12-31", (0, [])), ("2001-08-27", "2021-12-31", (0, []))]


@needs_stored
def test_no_chance_rule_holds_a_fund_without_its_data_on_the_stored_window(stored):
    st, panel = stored
    for c in range(200):
        wn, wd = h044_noise.chance_weights(panel, st.symbols, c)
        assert zeroed_from_presence(panel, wn, wd) == (0, []), c
