"""Independent review of the Stack 1 build (card H042): tests that show the findings in
research/audits/h042-build-review.md.

A test marked xfail(strict=True) shows a defect that is not fixed: it fails today and will pass (and so fail the
suite, as XPASS) once the defect is fixed, at which point its marker should be removed. The other tests pass and
guard a claim the review checked.

Synthetic data only, and sandboxes in pytest's temporary folder: no real price is read, no ledger or report of the lab
is written. PAPER research only.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal, config
from qlab.backtest.engine import ADDED_FUND_BPS, CostModel
from qlab.data.panel import Panel
from qlab.research import cards, runner, stack_noise
from qlab.strategies.stack1 import CARD_PARAMS, CrossAssetStack

from .synth import random_panel

ROOT = Path(__file__).resolve().parents[1]
SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
# the stored first dates (data/cache/manifest.json on 2026-12-12); every price below is made up
FIRST = {"SPY": "1993-01-29", "QQQ": "1999-03-10", "IWM": "2000-05-26", "TLT": "2002-07-30", "IEF": "2002-07-30",
         "GLD": "2004-11-18", "HYG": "2007-04-11", "LQD": "2002-07-30", "EFA": "2001-08-27", "EEM": "2003-04-14",
         **{s: "1998-12-22" for s in SECTORS}, "USO": "2006-04-10", "DBA": "2007-01-05", "UUP": "2007-03-01",
         "FXY": "2007-02-13", "TIP": "2003-12-05", "BWX": "2007-10-11"}


def trend_world(seed: int = 3) -> Panel:
    """A made-up world in which every signal of the card's stack is persistent: each fund rises steadily at its own
    rate (so rankings keep their order month after month), the spread is always +1 (XA11 always in IEF), the bill
    rate falls steadily (XA23 always in SPY) and SPY, EFA and EEM pay steady dividends. It says nothing about markets;
    it only makes the card stack's holding pattern easy to see."""
    sess = cal.sessions("1990-01-02", "2021-12-31")
    T = len(sess)
    rng = np.random.default_rng(seed)
    t = np.arange(T) / 252.0
    o, c, div = {}, {}, {}
    for k, s in enumerate(FIRST):
        close = 50.0 * np.exp((0.06 + 0.006 * k) * t + np.cumsum(rng.normal(0.0, 0.0005, T)))
        opn = close * np.exp(rng.normal(0.0, 0.0002, T))
        before = sess < pd.Timestamp(FIRST[s])
        close[before] = np.nan
        opn[before] = np.nan
        d = np.zeros(T)
        if s in ("SPY", "EFA", "EEM"):
            d[::63] = np.nan_to_num(close[::63] * (0.004 + 0.0001 * k))
        o[s], c[s], div[s] = opn, close, d
    o["T10Y3M"] = c["T10Y3M"] = np.full(T, 1.0)
    div["T10Y3M"] = np.zeros(T)
    O, C = pd.DataFrame(o, index=sess), pd.DataFrame(c, index=sess)
    fields = {"o": O, "c": C, "h": np.maximum(O, C), "l": np.minimum(O, C),
              "v": pd.DataFrame(1e6, index=sess, columns=O.columns), "raw_o": O.copy(), "raw_c": C.copy(),
              "dividend": pd.DataFrame(div, index=sess)}
    aux = {"RF": pd.Series(np.linspace(0.05, 0.001, T), index=sess), "VIX": pd.Series(20.0, index=sess)}
    return Panel(sess, fields, aux)


def held_exposure_and_turnover(st: CrossAssetStack, panel: Panel) -> tuple[float, float]:
    """Mean of the held weights' sum over every segment from S*, and traded weight per year (both directions):
    positions only."""
    wn, wd = st.weights(panel)
    s0 = st.score_start(panel)
    wn, wd = wn.loc[s0:].to_numpy(), wd.loc[s0:].to_numpy()
    seg = np.empty((2 * len(wn), wn.shape[1]))
    seg[0::2], seg[1::2] = wn, wd
    return float(seg.sum(axis=1).mean()), float(np.abs(np.diff(seg, axis=0)).sum() / (len(wn) / 252.0))


# =====================================================================================================================
# SHOULD FIX 1: the stack noise test's chance stacks do not keep the card stack's holding pattern
# =====================================================================================================================
def test_the_card_stack_on_the_trend_world_is_what_the_finding_says():
    # The premise of the next test, checked so that its failure cannot come from a broken world.
    p = trend_world()
    base = CrossAssetStack(**CARD_PARAMS)
    assert base.score_start(p) == pd.Timestamp("2007-11-01")
    sw = base.sleeve_weights(p)
    s0 = base.score_start(p)
    for sid in ("XA11", "XA23", "XA03", "XA05", "XA08", "XA09", "XA14"):
        assert sw[sid][1].loc[s0:].sum(axis=1).min() == pytest.approx(1.0), sid      # always fully invested
    exposure, turnover = held_exposure_and_turnover(base, p)
    assert exposure > 0.9 and turnover < 6.0


@pytest.mark.xfail(strict=True, reason=(
    "SHOULD FIX 1 (research/audits/h042-build-review.md): CrossAssetStack.chance_stack draws a fresh coin flip or "
    "random score at every decision, so a chance stack holds the timers and XA01/XA02 half the time and changes its "
    "rankings almost every month, whatever the card stack does. Its exposure and turnover are not the card stack's."))
def test_chance_stacks_keep_the_card_stacks_exposure_and_turnover():
    # RULES-V2 item 9: "no-edge stacks built exactly as a real stack would be". On a world where every card signal
    # is persistent, a chance stack that keeps the holding pattern and removes only the timing must be about as
    # invested as the card stack and trade about as much. Today: about 0.70 against 0.93 invested, and about 10
    # times capital a year against under 5 (the same chance numbers come out on any world with these first dates,
    # because the chance stacks read no price).
    p = trend_world()
    base = CrossAssetStack(**CARD_PARAMS)
    card_exposure, card_turnover = held_exposure_and_turnover(base, p)
    seeds = [s["seed"] for s in stack_noise.settings(4)]                    # the noise test's own first four stacks
    got = [held_exposure_and_turnover(base.chance_stack(seed), p) for seed in seeds]
    chance_exposure = float(np.mean([e for e, _ in got]))
    chance_turnover = float(np.mean([t for _, t in got]))
    assert chance_exposure >= card_exposure - 0.03, (chance_exposure, card_exposure)
    assert chance_turnover <= 1.25 * card_turnover, (chance_turnover, card_turnover)


# =====================================================================================================================
# SHOULD FIX 2: nothing holds a gates-v2 card's one counted run until the v2 noise tests have passed
# =====================================================================================================================
@pytest.fixture()
def v2_sandbox(tmp_path, monkeypatch):
    """A toy card that declares `gates: v2`, on made-up prices, with its own empty ledger and report folder."""
    panel = random_panel(start="2000-01-03", end="2021-12-31", symbols=("AAA", "BBB"), seed=5)
    monkeypatch.setattr(runner, "build_panel", lambda symbols, start=None, end=None: panel.copy())
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    card_file = tmp_path / "T998.md"
    card_file.write_text("---\nid: T998\n---\ntoy card for the review\n")
    meta = {"id": "T998", "title": "toy gates-v2 card", "family": "test_v2_guard", "status": "CARD",
            "novelty": "none", "strategy": "turn_of_month", "params": {"symbol": "AAA"}, "null": "shift",
            "t_hurdle": 3.0, "benchmarks": ["BBB"], "gates": "v2"}
    card = cards.Card(card_file, meta, "body")
    monkeypatch.setattr(cards, "find", lambda hyp_id: card)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(runner, "N_TWINS_SHIFT", 50)
    monkeypatch.setattr(runner.store, "dataset_fingerprint", lambda names: "synthetic")
    monkeypatch.setattr(Path, "relative_to", lambda self, other: self, raising=False)
    return tmp_path


@pytest.mark.xfail(strict=True, reason=(
    "SHOULD FIX 2 (research/audits/h042-build-review.md): runner.run_prelock judges a `gates: v2` card by v2 and "
    "records its counted trial with no check that the v2 noise tests (funds, stocks, stacks) have passed; "
    "`qlab research run --all` would spend H042's one run today."))
def test_a_gates_v2_card_is_refused_until_the_v2_noise_tests_pass(v2_sandbox):
    # Card H042, Tombstone: "The counted run waits until the fresh noise tests (funds, stocks and stacks) each pass
    # at most 5% of no-edge strategies. If any test does not, the card waits for the owner." This sandbox holds no
    # noise test result of any kind, so the run must be refused before any trial is recorded.
    with pytest.raises(runner.PipelineError):
        runner.run_prelock("T998")


# =====================================================================================================================
# NOTE 4: a panel without the dividend field reads as "no dividends" instead of failing closed
# =====================================================================================================================
@pytest.mark.xfail(strict=True, reason=(
    "NOTE 4 (research/audits/h042-build-review.md): _Data reads a panel without `dividend` as zero dividends, so "
    "XA09 silently holds EEM (the earliest ticker of three equal yields) every month instead of failing closed. "
    "The counted run's panel always carries the field (build_panel), so the run itself is not affected."))
def test_xa09_fails_closed_on_a_panel_without_dividends():
    p = trend_world()
    fields = {k: v for k, v in p.fields.items() if k != "dividend"}
    bare = Panel(p.sessions, fields, p.aux)
    with pytest.raises(ValueError):
        CrossAssetStack(**CARD_PARAMS).weights(bare)


# =====================================================================================================================
# NOTE 6 (checked, holds): the engine's new default cost table changes no past card and no listed bot
# =====================================================================================================================
def _strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from _strings(k)
            yield from _strings(v)
    elif isinstance(x, (list, tuple)):
        for v in x:
            yield from _strings(v)


def test_no_other_card_or_listed_bot_trades_the_six_added_funds():
    # CostModel() now charges 10 bp per side on USO, DBA, UUP, FXY, TIP and BWX (engine.ADDED_FUND_BPS) and 1.5 bp on
    # everything else, exactly as before. So no past card's numbers and no live fund bot change, as long as none of
    # them names one of the six. This keeps that true: a card or bot that adds one must say so (CONVENTIONS, Costs).
    six = set(ADDED_FUND_BPS)
    assert six == {"USO", "DBA", "UUP", "FXY", "TIP", "BWX"}
    for card in cards.all_cards():
        if card.id == "H042":
            continue
        named = six & set(_strings({"params": card.meta.get("params"), "neighbors": card.meta.get("neighbors"),
                                    "benchmarks": card.meta.get("benchmarks")}))
        assert not named, (card.id, sorted(named))
    bots = yaml.safe_load((ROOT / "config" / "bots.yaml").read_text()) or {}
    for bot in bots.get("bots") or []:
        named = six & set(_strings(bot.get("params")))
        assert not named, (bot.get("id"), sorted(named))
    for sym in ("SPY", "IEF", "TLT", "QQQ", "GLD", "XLK"):
        assert CostModel().side_cost(sym) == pytest.approx(1.5e-4, abs=1e-18)
