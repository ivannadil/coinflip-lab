"""The four mean-reversion cards registered on 2026-11-28 (H017 to H020): the behaviour
each card states, and the look-ahead scramble test for every declared setting.

These tests were written from the hypothesis cards alone, without reading the strategy
classes, so the tests and the code are two independent readings of the same rules.
Expected weights are worked out by hand in the comments. The only formula used as an
expected value is the slot size 1 / max(max_slots, n), on tables too large to write out.
Synthetic prices prove the software, never the market.

Sessions are numbered from 0, so "the 20th session" is number 19. night[s] runs from
the close of s-1 to the open of s; day[s] from the open of s to its close.
"""
from __future__ import annotations

from collections import Counter

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.backtest import leak
from qlab.strategies import incubator as inc
from tests.synth import panel_from_prices, random_panel

SECTORS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]


# ----------------------------------------------------------------------------- helpers

def _sessions(n: int) -> pd.DatetimeIndex:
    return cal.sessions("2019-01-02", "2019-12-31")[:n]


def _flat_raw_prices(p):
    """Every card reads total-return adjusted closes ("so an ex-dividend drop is not counted
    as a fall"). The unadjusted prices are set to a flat 50 here, so a rule that read them
    instead would see no move at all and fail these tests."""
    for raw in ("raw_o", "raw_c"):
        p.fields[raw] = pd.DataFrame(50.0, index=p.sessions, columns=p.fields["c"].columns)
    return p


def _panel(closes: dict, open_price: float = 100.0):
    """A panel built from close paths. Every open is one fixed price, so a rule that read
    opens, or day and night returns, instead of closes would not reproduce these tests."""
    n = len(next(iter(closes.values())))
    return _flat_raw_prices(panel_from_prices(_sessions(n), {s: [open_price] * n for s in closes}, closes))


def _wiggle(n: int) -> list[float]:
    """Flat with small wiggles: 101 on even sessions, 99 on odd ones. Any 20 in a row
    average 100 with a population standard deviation of exactly 1 (lower band 98)."""
    return [101.0 if i % 2 == 0 else 99.0 for i in range(n)]


def _held(w: pd.DataFrame, sym: str = "SPY") -> list[int]:
    """Numbers of the sessions whose weight is not zero."""
    return [i for i, x in enumerate(w[sym].to_numpy(dtype=float)) if x != 0.0]


def _values(*tables: pd.DataFrame) -> set:
    """The distinct weights in the tables. A NaN equals nothing, so it is never allowed."""
    out: set = set()
    for w in tables:
        out |= {float(x) for x in np.unique(w.to_numpy(dtype=float))}
    return out


def _table(rows: dict, columns, n: int) -> pd.DataFrame:
    """A weight table of n sessions: zero everywhere except the listed session rows."""
    out = pd.DataFrame(0.0, index=_sessions(n), columns=list(columns))
    for s, row in rows.items():
        out.iloc[s] = row
    return out


def _differences(got: pd.DataFrame, want: pd.DataFrame) -> list:
    """Sessions where two weight tables differ, as (number, got, want). Empty when equal."""
    g = got[list(want.columns)].to_numpy(dtype=float)
    w = want.to_numpy(dtype=float)
    bad = ~np.isclose(g, w, rtol=0.0, atol=1e-12).all(axis=1)
    return [(int(i), [round(float(x), 6) for x in g[i]], [round(float(x), 6) for x in w[i]])
            for i in np.flatnonzero(bad)][:6]


# ===================================================================== H017 band_reversion
#
# The band at the close of t uses the closes of t-19..t, t included: M = their average,
# S = their population standard deviation, L = M - k x S. Off -> on when close < L;
# on -> off when close >= M.

def _band_path() -> list[float]:
    """Sixty closes, worked by hand.

    number  close  window                                    band                        state after
      5      80    only 6 closes exist                       none before 20 closes       off
     25      94    6..25: ten 101s, nine 99s, 94             M 1995/20 = 99.75           ON
                   squared deviations 10 x 1.25^2 + 9 x 0.75^2 + 5.75^2 = 53.75,
                   S = sqrt(53.75/20) = 1.639, L = 99.75 - 3.279 = 96.47 > 94
     26      90    7..26: nine 99s, nine 101s, 94, 90        M 1984/20 = 99.20           on
                   S = sqrt(141.2/20) = 2.657, L = 93.89 > 90: a second close below the band
     27      95    8..27: sum 1980                           M 99.00 > 95                on
     28      97    9..28: sum 1976                           M 98.80 > 97                on
     29      98    10..29: sum 1975                          M 98.75 > 98                on
     30     100    11..30: sum 1974                          M 98.70 <= 100              OFF
     53      94    34..53: ten 101s, nine 99s, 94            L 96.47 > 94 (as number 25) ON
     54     101    35..54: sum 1995                          M 99.75 <= 101              OFF

    At number 25 the 20 closes before it (5..24) still hold the 80; their band is
    99.05 - 2 x 4.48 = 90.1, so a rule that judged a close against the band of the
    earlier sessions would not enter there. The 80 itself is far below a band built from
    the six closes that exist by then (96.8 - 2 x 7.6 = 81.7), so a rule that started
    before 20 closes exist would trade at number 5."""
    c = _wiggle(60)
    c[5] = 80.0
    c[25:31] = [94.0, 90.0, 95.0, 97.0, 98.0, 100.0]
    c[53] = 94.0
    return c


def test_h017_close_timing_holds_from_the_entry_close_to_the_exit_close():
    p = _panel({"SPY": _band_path()})
    baseline = {"symbol": "SPY", "length": 20, "k": 2.0, "timing": "close"}
    for st in (inc.make("band_reversion"), inc.make("band_reversion", baseline)):
        wn, wd = st.weights(p)
        assert st.symbols == ["SPY"] and list(wn.columns) == ["SPY"] and list(wd.columns) == ["SPY"]
        assert wn.index.equals(p.sessions) and wd.index.equals(p.sessions)
        # "the weight of night[s] and of day[s] both equal the state after the close of s-1":
        # entry close 25, exit close 30 -> night and day of 26..30; then the one-session
        # trade (entry close 53, exit close 54) -> night and day of 54.
        assert _held(wn) == [26, 27, 28, 29, 30, 54]
        assert _held(wd) == [26, 27, 28, 29, 30, 54]
        # "A second close below the band while the state is on changes nothing: no second
        # purchase, no added size." Number 26 is such a close; the weight stays exactly 1.
        assert wn["SPY"].iloc[27] == 1.0 and wd["SPY"].iloc[27] == 1.0
        assert _values(wn, wd) == {0.0, 1.0}


def test_h017_open_timing_trades_one_auction_later():
    p = _panel({"SPY": _band_path()})
    st = inc.make("band_reversion", {"timing": "open"})
    wn, wd = st.weights(p)
    # "the weight of day[s] equals the state after the close of s-1, and the weight of
    # night[s] equals the state after the close of s-2": day[26] .. night[31], and the
    # one-session trade is day[54] and night[55].
    assert _held(wd) == [26, 27, 28, 29, 30, 54]
    assert _held(wn) == [27, 28, 29, 30, 31, 55]
    assert _values(wn, wd) == {0.0, 1.0}


def test_h017_no_state_before_twenty_closes_and_the_twentieth_close_can_signal():
    st = inc.make("band_reversion")
    # A deep dip at the 19th close (number 18), back to 99 at the 20th. Only 19 closes
    # exist at the dip, so there is no state. At number 19 the window 0..19 averages
    # (9 x 101 + 10 x 99 + 80)/20 = 98.95 and 99 is far above its lower band: still off.
    c = _wiggle(40)
    c[18] = 80.0
    wn, wd = st.weights(_panel({"SPY": c}))
    assert _held(wn) == [] and _held(wd) == []

    # The same kind of drop one session later is the first possible signal: the window
    # 0..19 is ten 101s, nine 99s and 94 (L = 96.47, as in the long path), so the state
    # turns on at number 19. Number 20 closes at 101 >= M = 1995/20 = 99.75: off again.
    c = _wiggle(40)
    c[19] = 94.0
    p = _panel({"SPY": c})
    wn, wd = st.weights(p)
    assert _held(wn) == [20] and _held(wd) == [20]
    wn, wd = inc.make("band_reversion", {"timing": "open"}).weights(p)
    assert _held(wd) == [20] and _held(wn) == [21]


def test_h017_band_uses_the_population_deviation_and_a_window_that_includes_the_close():
    # Population against sample. Number 25 closes at 97.7. Window 6..25: ten 101s, nine
    # 99s and 97.7; sum 1998.7, M = 99.935. Squared deviations
    # 10 x 1.065^2 + 9 x 0.935^2 + 2.235^2 = 11.34225 + 7.868025 + 4.995225 = 24.2055.
    #   population: S = sqrt(24.2055/20) = 1.1001, L = 99.935 - 2.2002 = 97.7348 -> 97.7 is below
    #   sample:     S = sqrt(24.2055/19) = 1.1287, L = 99.935 - 2.2574 = 97.6776 -> 97.7 is not
    # The card divides by 20, so this is an entry. Number 26 closes at 101 >= M = 99.935.
    c = _wiggle(40)
    c[25] = 97.7
    wn, wd = inc.make("band_reversion").weights(_panel({"SPY": c}))
    assert _held(wn) == [26] and _held(wd) == [26]

    # The window includes the close being judged. Number 25 closes at 97.9. Window 6..25:
    # sum 1998.9, M = 99.945; squared deviations 10 x 1.055^2 + 9 x 0.945^2 + 2.045^2 =
    # 23.3495, S = sqrt(23.3495/20) = 1.0805, L = 99.945 - 2.161 = 97.784 -> 97.9 is NOT
    # below it. The band of the 20 closes before it (ten 101s, ten 99s) is 98, which 97.9
    # would break; that is not the card's band.
    c = _wiggle(40)
    c[25] = 97.9
    p = _panel({"SPY": c})
    wn, wd = inc.make("band_reversion").weights(p)
    assert _held(wn) == [] and _held(wd) == []
    # The declared neighbour k = 1.5 puts the band at 99.945 - 1.5 x 1.0805 = 98.324,
    # which 97.9 does break. Number 26 closes at 101 >= 99.945, so one session is held.
    wn, wd = inc.make("band_reversion", {"k": 1.5}).weights(p)
    assert _held(wn) == [26] and _held(wd) == [26]


def test_h017_a_close_exactly_at_the_middle_line_ends_the_trade():
    # Number 25 closes at 81 (window 6..25: M = 99.1, S = 4.26, L = 90.57): on.
    # Number 26 closes at 99. Window 7..26: nine 99s, nine 101s, 81 and 99; the sum is
    # 1980, so M = 99 exactly (whole numbers, so the average has no rounding).
    # "it turns off when close[t] >= M[t]": at the line counts, so only number 26 is held.
    # (A rule that needed a close above the line would also hold 27, where the close is 99
    # against M = 99 again, and 28.)
    c = _wiggle(40)
    c[25], c[26] = 81.0, 99.0
    wn, wd = inc.make("band_reversion").weights(_panel({"SPY": c}))
    assert _held(wn) == [26] and _held(wd) == [26]


def test_h017_symbol_and_length_parameters_are_used():
    # The fund named by `symbol` is the one read and the one traded.
    p = _panel({"SPY": _wiggle(60), "QQQ": _band_path()})
    st = inc.make("band_reversion", {"symbol": "QQQ"})
    wn, wd = st.weights(p)
    assert st.symbols == ["QQQ"] and list(wd.columns) == ["QQQ"]
    assert _held(wn, "QQQ") == [26, 27, 28, 29, 30, 54] and _held(wd, "QQQ") == [26, 27, 28, 29, 30, 54]
    wn, wd = inc.make("band_reversion").weights(p)          # SPY only wiggles: never a signal
    assert _held(wn) == [] and _held(wd) == []

    # `length` 10: the first possible signal is the 10th close (number 9). Window 0..9:
    # five 101s, four 99s and 94; M = 995/10 = 99.5, squared deviations
    # 5 x 1.5^2 + 4 x 0.5^2 + 5.5^2 = 42.5, S = sqrt(42.5/10) = 2.06, L = 95.38 > 94: on.
    # Number 10 closes at 101 >= M = 995/10 = 99.5 (window 1..10): off. With the baseline
    # length of 20 the drop comes before 20 closes exist and nothing is held.
    c = _wiggle(30)
    c[9] = 94.0
    p = _panel({"SPY": c})
    wn, wd = inc.make("band_reversion", {"length": 10}).weights(p)
    assert _held(wn) == [10] and _held(wd) == [10]
    wn, wd = inc.make("band_reversion").weights(p)
    assert _held(wn) == [] and _held(wd) == []


def test_h017_a_missing_close_carries_the_state_unchanged():
    # "If any of the 20 closes in the window, or the current close, is missing, the state
    # is carried unchanged from the previous session: no entry, no exit, no order."
    st = inc.make("band_reversion")
    # On at the close of 25 (94, as in the long path); the close of 26 is missing. The
    # windows of 26..45 all contain number 26, so the state stays on through closes of
    # 101 that are above any middle line. Number 46: window 27..46 is ten 101s and ten
    # 99s, M = 100, and the close is 101: off. Held: sessions 26..46.
    c = _wiggle(60)
    c[25], c[26] = 94.0, float("nan")
    wn, wd = st.weights(_panel({"SPY": c}))
    assert _held(wn) == list(range(26, 47)) and _held(wd) == list(range(26, 47))
    assert _values(wn, wd) == {0.0, 1.0}
    # Off, with the close of 10 missing: the windows of 10..29 are incomplete, so the 94
    # at number 25 is no entry. From number 30 the window is complete and nothing breaks it.
    c = _wiggle(60)
    c[10], c[25] = float("nan"), 94.0
    wn, wd = st.weights(_panel({"SPY": c}))
    assert _held(wn) == [] and _held(wd) == []


# ============================================================== H018 sector_band_reversion
#
# Each sector runs the H017 state machine on its own closes. After the close of t, with n
# sectors on, each of them gets 1 / max(max_slots, n); the others get zero.

def _dip(n: int, drop: int, back: int) -> list[float]:
    """Flat wiggles, 94 at the close numbered `drop`, 95 at every close after it, and 103
    at the close numbered `back`. Alone, such a fund turns on at `drop` and off at `back`:
    94 is below a band of about 96.4 (nineteen wiggle closes and itself, as in H017);
    each 95 stays below a middle line that never falls under 96 in these tests (at most
    15 low closes in a window: (3 x 101 + 2 x 99 + 94 + 14 x 95)/20 = 96.25); and 103 is
    above the average of 20 closes that are all at most 103."""
    c = _wiggle(n)
    c[drop] = 94.0
    c[drop + 1:back] = [95.0] * (back - drop - 1)
    c[back] = 103.0
    return c


FOUR = {"XLB": (25, 40), "XLE": (27, 36), "XLF": (29, 38), "XLI": (31, 34)}     # (drop, back)
T, Q = 1.0 / 3.0, 1.0 / 4.0
# The weight each sector carries on session s, set after the close of s-1.
#   on after closes:  XLB 25..39   XLE 27..35   XLF 29..37   XLI 31..33
FOUR_BY_SESSION = {
    26: (T, 0, 0, 0), 27: (T, 0, 0, 0),                        # one on: a third
    28: (T, T, 0, 0), 29: (T, T, 0, 0),                        # two on: a third each
    30: (T, T, T, 0), 31: (T, T, T, 0),                        # three on: fully invested
    32: (Q, Q, Q, Q), 33: (Q, Q, Q, Q), 34: (Q, Q, Q, Q),      # the fourth turns on: all resized to 1/4
    35: (T, T, T, 0), 36: (T, T, T, 0),                        # XLI off: back to a third each
    37: (T, 0, T, 0), 38: (T, 0, T, 0),                        # XLE off
    39: (T, 0, 0, 0), 40: (T, 0, 0, 0),                        # XLF off; XLB off after the close of 40
}


def _four_sector_panel():
    return _panel({sym: _dip(60, drop, back) for sym, (drop, back) in FOUR.items()})


def test_h018_each_held_sector_gets_one_over_max_slots_or_n():
    p = _four_sector_panel()
    names = list(FOUR)
    want = _table(FOUR_BY_SESSION, names, 60)
    st = inc.make("sector_band_reversion", {"sectors": names, "length": 20, "k": 2.0, "timing": "close", "max_slots": 3})
    assert st.symbols == names
    wn, wd = st.weights(p)
    assert list(wn.columns) == names and list(wd.columns) == names
    assert wn.index.equals(p.sessions) and wd.index.equals(p.sessions)
    # timing close: "the weight of night[s] and day[s] for each sector both equal that
    # sector's weight computed after the close of s-1"
    assert _differences(wn, want) == []
    assert _differences(wd, want) == []
    assert max(wn.sum(axis=1).max(), wd.sum(axis=1).max()) <= 1.0 + 1e-12

    # timing open: "the weight of day[s] equals the weight computed after the close of s-1,
    # and night[s] carries the weight computed after the close of s-2"
    want_night = _table({s + 1: row for s, row in FOUR_BY_SESSION.items()}, names, 60)
    wn, wd = inc.make("sector_band_reversion", {"sectors": names, "timing": "open"}).weights(p)
    assert _differences(wd, want) == []
    assert _differences(wn, want_night) == []
    assert max(wn.sum(axis=1).max(), wd.sum(axis=1).max()) <= 1.0 + 1e-12


def test_h018_symbols_follow_the_sectors_list_and_unlisted_funds_do_not_count():
    p = _four_sector_panel()
    names = ["XLI", "XLB", "XLF"]                               # not the panel's order, and no XLE
    st = inc.make("sector_band_reversion", {"sectors": names})
    assert st.symbols == names
    wn, wd = st.weights(p)
    assert list(wn.columns) == names and list(wd.columns) == names
    # Never more than three of the listed sectors are on, so every held slot is a third,
    # also on sessions 32..34 where XLE (not listed) would have made it four.
    want = pd.DataFrame(0.0, index=p.sessions, columns=names)
    want.iloc[32:35, 0] = T                                     # XLI on after closes 31..33
    want.iloc[26:41, 1] = T                                     # XLB on after closes 25..39
    want.iloc[30:39, 2] = T                                     # XLF on after closes 29..37
    assert _differences(wn, want) == [] and _differences(wd, want) == []


def _nine_sector_panel():
    """Sector number i, in the card's order, dips at the close numbered 25 + i and is back
    at 36 + i. Alone it is on after closes 25 + i .. 35 + i, so it is held on sessions
    26 + i .. 36 + i. All nine are held together on sessions 34, 35 and 36."""
    return _panel({sym: _dip(60, 25 + i, 36 + i) for i, sym in enumerate(SECTORS)})


# How many of the nine are held on each session (sessions s with 26 + i <= s <= 36 + i).
NINE_HELD = {26: 1, 27: 2, 28: 3, 29: 4, 30: 5, 31: 6, 32: 7, 33: 8, 34: 9, 35: 9, 36: 9,
             37: 8, 38: 7, 39: 6, 40: 5, 41: 4, 42: 3, 43: 2, 44: 1}


def test_h018_nine_sectors_at_the_baseline_and_with_fixed_one_ninth_slots():
    p = _nine_sector_panel()
    st = inc.make("sector_band_reversion")
    assert st.symbols == SECTORS

    # Baseline: each held sector gets 1 / max(3, n).
    want = pd.DataFrame(0.0, index=p.sessions, columns=SECTORS)
    for i in range(9):
        for s in range(26 + i, 37 + i):
            want.iloc[s, i] = 1.0 / max(3, NINE_HELD[s])
    wn, wd = st.weights(p)
    assert list(wd.columns) == SECTORS
    assert _differences(wn, want) == [] and _differences(wd, want) == []
    assert max(wn.sum(axis=1).max(), wd.sum(axis=1).max()) <= 1.0 + 1e-12

    # Neighbour max_slots 9: "each sector, when on, holds 1/9 of capital whatever the
    # others do."
    ninth = pd.DataFrame(0.0, index=p.sessions, columns=SECTORS)
    for i in range(9):
        ninth.iloc[26 + i:37 + i, i] = 1.0 / 9.0
    wn, wd = inc.make("sector_band_reversion", {"max_slots": 9}).weights(p)
    assert _differences(wn, ninth) == [] and _differences(wd, ninth) == []
    total = wd.sum(axis=1)
    assert total.max() <= 1.0 + 1e-12
    assert np.allclose(total.iloc[34:37], 1.0)                 # all nine on: fully invested


def test_h018_each_sector_follows_the_single_fund_rule_on_its_own_closes():
    hand = _nine_sector_panel()
    noise = random_panel(end="2003-12-31", symbols=SECTORS, seed=18)
    gap = noise.copy()
    gap.fields["c"].iloc[500, 2] = float("nan")                 # one missing close in one sector
    for label, p in (("hand-built", hand), ("random walk", noise), ("random walk with a missing close", gap)):
        for timing in ("close", "open"):
            sn, sd = inc.make("sector_band_reversion", {"timing": timing}).weights(p)
            for sym in SECTORS:
                bn, bd = inc.make("band_reversion", {"symbol": sym, "timing": timing}).weights(p)
                assert ((sn[sym] > 0).to_numpy() == (bn[sym] == 1).to_numpy()).all(), (label, timing, sym, "night")
                assert ((sd[sym] > 0).to_numpy() == (bd[sym] == 1).to_numpy()).all(), (label, timing, sym, "day")
            assert (sd > 0).to_numpy().any(), (label, timing)
            for w in (sn, sd):
                on = (w > 0).to_numpy()
                n = on.sum(axis=1)
                size = np.where(n > 0, 1.0 / np.maximum(3, n), 0.0)        # 1 / max(max_slots, n)
                assert np.allclose(w.to_numpy(dtype=float), on * size[:, None], rtol=0.0, atol=1e-12), (label, timing)
                assert w.sum(axis=1).max() <= 1.0 + 1e-12, (label, timing)


def _schedules(wn: pd.DataFrame, wd: pd.DataFrame, symbols) -> dict:
    """For each fund: its night weights followed by its day weights, as one tuple."""
    return {s: tuple(np.round(np.r_[wn[s].to_numpy(dtype=float), wd[s].to_numpy(dtype=float)], 12))
            for s in symbols}


def test_h018_twin_is_one_relabelling_of_the_sectors():
    # "The twin's weight for sector p(i) on every segment equals the strategy's weight for
    # sector i on that segment ... only which sector is held changes."
    p = _four_sector_panel()
    names = list(FOUR)
    for timing in ("close", "open"):
        st = inc.make("sector_band_reversion", {"sectors": names, "timing": timing})
        wn, wd = st.weights(p)
        own = _schedules(wn, wd, names)
        assert len(set(own.values())) == 4                      # four different schedules
        whose = {schedule: sym for sym, schedule in own.items()}
        rng = np.random.default_rng(1800)
        seen = Counter()
        for _ in range(60):
            tn, td = st.null_weights(p, rng)
            assert sorted(tn.columns) == sorted(names) and sorted(td.columns) == sorted(names)
            assert tn.index.equals(p.sessions) and td.index.equals(p.sessions)
            twin = _schedules(tn, td, names)
            # the same columns under other labels, one relabelling for nights and days alike
            assert sorted(twin.values()) == sorted(own.values()), timing
            # the same total exposure on every segment
            assert np.allclose(tn.sum(axis=1).to_numpy(), wn.sum(axis=1).to_numpy(), rtol=0.0, atol=1e-12)
            assert np.allclose(td.sum(axis=1).to_numpy(), wd.sum(axis=1).to_numpy(), rtol=0.0, atol=1e-12)
            seen[tuple(whose[twin[sym]] for sym in names)] += 1
        assert any(order != tuple(names) for order in seen), timing      # not always the strategy itself
        assert len(seen) > 1, timing                                     # and not always the same twin

    # The baseline's nine sectors, a few draws.
    p9 = _nine_sector_panel()
    st = inc.make("sector_band_reversion")
    wn, wd = st.weights(p9)
    own = _schedules(wn, wd, SECTORS)
    rng = np.random.default_rng(1801)
    different = 0
    for _ in range(20):
        tn, td = st.null_weights(p9, rng)
        twin = _schedules(tn, td, SECTORS)
        assert sorted(twin.values()) == sorted(own.values())
        assert np.allclose(td.sum(axis=1).to_numpy(), wd.sum(axis=1).to_numpy(), rtol=0.0, atol=1e-12)
        different += twin != own
    assert different > 0


def test_h018_twin_draws_every_ordering_of_the_labels():
    # "draw one uniformly random permutation p of the nine sector labels (every ordering
    # equally likely)". With three sectors there are six orderings; in 300 draws each is
    # expected 50 times. The bounds are loose (a fair draw leaves them about once in a
    # million); they catch a shuffle that can never give some ordering, such as a rotation
    # or one that never returns the strategy's own labels.
    p = _four_sector_panel()
    names = ["XLB", "XLE", "XLF"]
    st = inc.make("sector_band_reversion", {"sectors": names})
    wn, wd = st.weights(p)
    own = _schedules(wn, wd, names)
    whose = {schedule: sym for sym, schedule in own.items()}
    assert len(whose) == 3
    rng = np.random.default_rng(1802)
    seen = Counter()
    for _ in range(300):
        tn, td = st.null_weights(p, rng)
        twin = _schedules(tn, td, names)
        seen[tuple(whose[twin[sym]] for sym in names)] += 1
    assert len(seen) == 6, sorted(seen.items())
    assert min(seen.values()) >= 20 and max(seen.values()) <= 85, sorted(seen.items())


# ============================================================ H019 weighted_reversal_index
#
# r[s] = close[s] / close[s-1] - 1. X[t] = w1 r[t] + w2 r[t-1] + w3 r[t-2] + w4 r[t-3].
# The signal is on when X[t] < 0. lag 0: night[s] and day[s] carry the signal of the close
# of s-1. lag 1: they carry the signal of the close of s-2.

# Daily returns in percent of sessions 1..21 (number 0 is the first close, 100).
#
# number  return   X with weights 4, 3, 2, 1              X with weights 1, 1, 1, 1
#    1     -1      needs five closes: none                 none
#    2     -1      none                                    none
#    3     +2      none                                    none
#    4     -1      -4 + 6 - 2 - 1     = -1     ON          -1 + 2 - 1 - 1     = -1    ON
#    5     +3      12 - 3 + 4 - 1     = +12    off          3 - 1 + 2 - 1     = +3    off
#    6     -1      -4 + 9 - 2 + 2     = +5     off         -1 + 3 - 1 + 2     = +3    off
#    7     -2      -8 - 3 + 6 - 1     = -6     ON          -2 - 1 + 3 - 1     = -1    ON
#    8     -1      -4 - 6 - 2 + 3     = -9     ON          -1 - 2 - 1 + 3     = -1    ON
#    9     +1       4 - 3 - 4 - 1     = -4     ON           1 - 1 - 2 - 1     = -3    ON
#   10     +3      12 + 3 - 2 - 2     = +11    off          3 + 1 - 1 - 2     = +1    off
#   11     -1      -4 + 9 + 2 - 1     = +6     off         -1 + 3 + 1 - 1     = +2    off
#   12      0       0 - 3 + 6 + 1     = +4     off          0 - 1 + 3 + 1     = +3    off
#   13     -1      -4 + 0 - 2 + 3     = -3     ON          -1 + 0 - 1 + 3     = +1    off   <- they disagree
#   14     +0.5     2 - 3 + 0 - 1     = -2     ON           0.5 - 1 + 0 - 1   = -1.5  ON
#   15     +1       4 + 1.5 - 2 + 0   = +3.5   off          1 + 0.5 - 1 + 0   = +0.5  off
#   16     -3     -12 + 3 + 1 - 1     = -9     ON          -3 + 1 + 0.5 - 1   = -2.5  ON
#   17     +0.5     2 - 9 + 2 + 0.5   = -4.5   ON           0.5 - 3 + 1 + 0.5 = -1    ON
#   18     +1       4 + 1.5 - 6 + 1   = +0.5   off          1 + 0.5 - 3 + 1   = -0.5  ON    <- they disagree
#   19     +1       4 + 3 + 1 - 3     = +5     off          1 + 1 + 0.5 - 3   = -0.5  ON    <- they disagree
#   20     +1       4 + 3 + 2 + 0.5   = +9.5   off          1 + 1 + 1 + 0.5   = +3.5  off
#   21     -1      the last session: no later session to act on
#
# The smallest |X| is half a percent, far above any rounding in the closes. The first three
# returns are chosen so that a sum over fewer than four returns (-4 at number 1, -7 at
# number 2) would wrongly switch on before five closes exist.
RETURNS_PCT = [-1, -1, 2, -1, 3, -1, -2, -1, 1, 3, -1, 0, -1, 0.5, 1, -3, 0.5, 1, 1, 1, -1]
ON_4321 = [4, 7, 8, 9, 13, 14, 16, 17]                  # closes at which the signal is on
ON_1111 = [4, 7, 8, 9, 14, 16, 17, 18, 19]


def _closes_from_returns(pct, first: float = 100.0) -> list[float]:
    c = [first]
    for r in pct:
        c.append(c[-1] * (1.0 + r / 100.0))
    return c


def test_h019_position_is_the_sign_of_the_weighted_sum_at_the_close_before():
    p = _panel({"SPY": _closes_from_returns(RETURNS_PCT)})
    baseline = {"symbol": "SPY", "weights": [4, 3, 2, 1], "lag": 0}
    for st in (inc.make("weighted_reversal_index"), inc.make("weighted_reversal_index", baseline)):
        wn, wd = st.weights(p)
        assert st.symbols == ["SPY"] and list(wn.columns) == ["SPY"] and list(wd.columns) == ["SPY"]
        assert wn.index.equals(p.sessions) and wd.index.equals(p.sessions)
        # lag 0: "the weight of night[s] and day[s] both equal the signal computed at the
        # close of s-1". Nothing before session 5: X needs five closes (numbers 0..4).
        assert _held(wn) == [t + 1 for t in ON_4321] == [5, 8, 9, 10, 14, 15, 17, 18]
        assert _held(wd) == [5, 8, 9, 10, 14, 15, 17, 18]
        assert _values(wn, wd) == {0.0, 1.0}

    # lag 1: "the weight of night[s] and day[s] both equal the signal computed at the
    # close of s-2".
    wn, wd = inc.make("weighted_reversal_index", {"lag": 1}).weights(p)
    assert _held(wn) == [t + 2 for t in ON_4321] == [6, 9, 10, 11, 15, 16, 18, 19]
    assert _held(wd) == [6, 9, 10, 11, 15, 16, 18, 19]
    assert _values(wn, wd) == {0.0, 1.0}


def test_h019_equal_weights_work_and_disagree_with_declining_weights_where_they_should():
    p = _panel({"SPY": _closes_from_returns(RETURNS_PCT)})
    wn, wd = inc.make("weighted_reversal_index", {"weights": [1, 1, 1, 1]}).weights(p)
    assert _held(wn) == [t + 1 for t in ON_1111] == [5, 8, 9, 10, 15, 17, 18, 19, 20]
    assert _held(wd) == [5, 8, 9, 10, 15, 17, 18, 19, 20]
    _, dd = inc.make("weighted_reversal_index", {"weights": [4, 3, 2, 1]}).weights(p)
    # Session 14 follows the close of 13 (declining -3, equal +1); sessions 19 and 20
    # follow the closes of 18 and 19 (declining +0.5 and +5, equal -0.5 twice).
    assert [dd["SPY"].iloc[s] for s in (14, 19, 20)] == [1.0, 0.0, 0.0]
    assert [wd["SPY"].iloc[s] for s in (14, 19, 20)] == [0.0, 1.0, 1.0]
    wn, wd = inc.make("weighted_reversal_index", {"weights": [1, 1, 1, 1], "lag": 1}).weights(p)
    assert _held(wn) == [6, 9, 10, 11, 16, 18, 19, 20, 21] and _held(wd) == [6, 9, 10, 11, 16, 18, 19, 20, 21]


def test_h019_a_weighted_sum_of_exactly_zero_is_off():
    # Closes in binary fractions, so every return and every sum below is exact.
    #   numbers 0..5   128            all returns 0                      X[4] = X[5] = 0  off
    #   number  6      130            r = 130/128 - 1 = +1/64            X = 4/64         off
    #   numbers 7, 8   130            r = 0                              X = 3/64, 2/64   off
    #   number  9      129.4921875    r = 255/256 - 1 = -1/256           X = -4/256 + 1/64 = 0 exactly: OFF
    #   number  10     129.4921875    r = 0                              X = 3 x -1/256   ON
    #   number  11     same                                              X = 2 x -1/256   ON
    #   number  12     same                                              X = 1 x -1/256   ON
    #   numbers 13, 14 same                                              X = 0            off
    # "The signal is on when X[t] < 0. X[t] = 0 counts as off."
    c = [128.0] * 6 + [130.0] * 3 + [129.4921875] * 6
    p = _panel({"SPY": c}, open_price=128.0)
    wn, wd = inc.make("weighted_reversal_index").weights(p)
    assert _held(wn) == [11, 12, 13] and _held(wd) == [11, 12, 13]
    wn, wd = inc.make("weighted_reversal_index", {"lag": 1}).weights(p)
    assert _held(wn) == [12, 13, 14] and _held(wd) == [12, 13, 14]
    # equal weights: X[9] = -1/256 + 1/64 > 0, X[10..12] = -1/256, X[13] = 0
    wn, wd = inc.make("weighted_reversal_index", {"weights": [1, 1, 1, 1]}).weights(p)
    assert _held(wn) == [11, 12, 13] and _held(wd) == [11, 12, 13]

    # The tie at number 9 is real: one cent lower there (129.48, r = -0.4%) gives
    # X = -1.6% + 1.5625% < 0, and session 10 is held too.
    c = [128.0] * 6 + [130.0] * 3 + [129.48] * 6
    wn, wd = inc.make("weighted_reversal_index").weights(_panel({"SPY": c}, open_price=128.0))
    assert _held(wn) == [10, 11, 12, 13] and _held(wd) == [10, 11, 12, 13]


def test_h019_symbol_parameter_is_used():
    flat = [100.0] * 22                                         # all returns 0: X = 0, never on
    p = _panel({"SPY": flat, "QQQ": _closes_from_returns(RETURNS_PCT)})
    st = inc.make("weighted_reversal_index", {"symbol": "QQQ"})
    wn, wd = st.weights(p)
    assert st.symbols == ["QQQ"] and list(wd.columns) == ["QQQ"]
    assert _held(wn, "QQQ") == [5, 8, 9, 10, 14, 15, 17, 18] and _held(wd, "QQQ") == [5, 8, 9, 10, 14, 15, 17, 18]
    wn, wd = inc.make("weighted_reversal_index").weights(p)
    assert _held(wn) == [] and _held(wd) == []


def test_h019_a_missing_close_carries_the_previous_signal():
    # "If any of the five closes is missing, the previous session's signal is carried: no
    # order is sent." The close of 10 is missing, so X is undefined at the closes of
    # 10..14 (each needs closes t-4..t). The signal at the close of 9 was on, so it stays
    # on through 14; at 15 the five closes 11..15 are complete again and X = +3.5: off.
    # On at closes 4, 7..14, 16, 17 -> sessions 5, 8..15, 17, 18.
    c = _closes_from_returns(RETURNS_PCT)
    c[10] = float("nan")
    p = _panel({"SPY": c})
    wn, wd = inc.make("weighted_reversal_index").weights(p)
    assert _held(wn) == [5, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18]
    assert _held(wd) == [5, 8, 9, 10, 11, 12, 13, 14, 15, 17, 18]
    assert _values(wn, wd) == {0.0, 1.0}
    # lag 1 acts on the same carried signal one close later.
    wn, wd = inc.make("weighted_reversal_index", {"lag": 1}).weights(p)
    assert _held(wn) == [6, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19]
    assert _held(wd) == [6, 9, 10, 11, 12, 13, 14, 15, 16, 18, 19]

    # The close of 2 is missing instead. X is undefined at the closes of 4, 5 and 6, and no
    # earlier signal exists to carry, so the bot stays in cash: the on-signal of the close
    # of 4 is lost. From the close of 7 (closes 3..7) the table above applies again.
    c = _closes_from_returns(RETURNS_PCT)
    c[2] = float("nan")
    wn, wd = inc.make("weighted_reversal_index").weights(_panel({"SPY": c}))
    assert _held(wn) == [8, 9, 10, 14, 15, 17, 18] and _held(wd) == [8, 9, 10, 14, 15, 17, 18]


# =============================================================== H020 high_volume_down_day
#
# Signal at t: close[t] < close[t-1] and V[t] / median(V[t-window] .. V[t-1]) > ratio.
# hold day: day[s] carries the signal of s-1, every night is zero. hold open_to_open:
# day[s] carries the signal of s-1 and night[s] the signal of s-2.

M = 1_000_000


def _volume_panel(closes, volumes, sessions: pd.DatetimeIndex | None = None):
    """SPY with the given closes and share volumes. On a down day (close to close) the
    open is half a point below the close, on every other day half a point above it, so
    the open-to-close move always points the other way from the close-to-close move. A
    rule that called "close below open" a down day gets every probe below wrong."""
    n = len(closes)
    opens = [closes[0]] + [c - 0.5 if c < prev else c + 0.5 for prev, c in zip(closes, closes[1:])]
    p = panel_from_prices(_sessions(n) if sessions is None else sessions, {"SPY": opens}, {"SPY": closes})
    p.fields["v"] = pd.DataFrame({"SPY": volumes}, index=p.sessions, dtype=float)
    return _flat_raw_prices(p)


def _volume_path(gap: float = 0.0):
    """58 sessions. Closes are 101 on even sessions and 100 on odd ones, so every odd
    session is a down day and every even one an up day, except where changed below.
    Volume is 1.0M except where listed. Window 20, ratio 1.5:

    number  day                     volume  median of the 20 before             signal
     11     down                    5.0M    only 11 earlier volumes             no
     19     down                    5.0M    only 19 earlier volumes             no
     20     down (99.5 after 100)   1.6M    0..19: eighteen 1.0M, two 5M -> 1.0M   YES (1.6; their mean is 1.4M)
     23     down                    1.5M    1.0M                                no: exactly 1.5 is not above 1.5
     25     down                    1.51M   1.0M                                YES
     26     down (99 after 100)     2.5M    1.0M                                YES, the second day running
     28     up                      3.0M    1.0M                                no: not a down day
     29     unchanged (101, 101)    3.0M    1.0M                                no: unchanged is not down
     34     up                      `gap`   zero or missing volume              no
     37     down                    4.0M    17..36 contains number 34           no
     54     down (99.5 after 100)   4.0M    34..53 contains number 34           no
     55     down (99 after 99.5)    1.8M    35..54: eighteen 1.0M, two 4M -> 1.0M  YES

    Every other down day has volume 1.0M against a median of 1.0M. Signals: 20, 25, 26, 55."""
    c = [101.0 if i % 2 == 0 else 100.0 for i in range(58)]
    v = [float(M)] * 58
    c[20], c[26], c[29], c[54], c[55] = 99.5, 99.0, 101.0, 99.5, 99.0
    for s, shares in {11: 5_000_000, 19: 5_000_000, 20: 1_600_000, 23: 1_500_000, 25: 1_510_000, 26: 2_500_000,
                      28: 3_000_000, 29: 3_000_000, 37: 4_000_000, 54: 4_000_000, 55: 1_800_000}.items():
        v[s] = float(shares)
    v[34] = gap
    return c, v


def test_h020_signal_is_a_down_day_on_volume_strictly_above_the_prior_median_times_ratio():
    baseline = {"symbol": "SPY", "window": 20, "ratio": 1.5, "hold": "day"}
    for gap in (0.0, float("nan")):                             # a zero volume, then a missing one
        p = _volume_panel(*_volume_path(gap))
        for st in (inc.make("high_volume_down_day"), inc.make("high_volume_down_day", baseline)):
            wn, wd = st.weights(p)
            assert st.symbols == ["SPY"] and list(wn.columns) == ["SPY"] and list(wd.columns) == ["SPY"]
            assert wn.index.equals(p.sessions) and wd.index.equals(p.sessions)
            # "the weight of day[s] equals the signal at s-1; every night weight is zero",
            # also between the two signals running (25 and 26): sold at the close of 26,
            # bought again at the open of 27.
            assert _held(wd) == [21, 26, 27, 56], gap
            assert _held(wn) == [], gap
            assert _values(wn, wd) == {0.0, 1.0}, gap

    # "or either close is missing, there is no signal at t": without the close of 25 there
    # is no down day at 25 and none at 26 (its earlier close is the missing one).
    c, v = _volume_path()
    c[25] = float("nan")
    wn, wd = inc.make("high_volume_down_day").weights(_volume_panel(c, v))
    assert _held(wd) == [21, 56] and _held(wn) == []


def test_h020_open_to_open_adds_the_night_after_the_held_day():
    p = _volume_panel(*_volume_path())
    wn, wd = inc.make("high_volume_down_day", {"hold": "open_to_open"}).weights(p)
    # "the weight of day[s] equals the signal at s-1, and the weight of night[s] equals the
    # signal at s-2": signals 20, 25, 26, 55. Day 26, night 27, day 27, night 28 join into
    # one holding.
    assert _held(wd) == [21, 26, 27, 56]
    assert _held(wn) == [22, 27, 28, 57]
    assert _values(wn, wd) == {0.0, 1.0}


def test_h020_the_median_is_over_the_prior_window_only():
    # Volumes alternate 1.0M (even sessions) and 2.0M (odd) for sessions 0..19, so the
    # median of the 20 sessions before number 20 is the average of the two middle values,
    # 1.5M. Number 20 is a down day (99.5 after 100).
    def panel(v20: int):
        c = [101.0 if i % 2 == 0 else 100.0 for i in range(24)]
        v = [1_000_000.0 if i % 2 == 0 else 2_000_000.0 for i in range(24)]
        c[20], v[20] = 99.5, float(v20)
        return _volume_panel(c, v)

    st = inc.make("high_volume_down_day")
    # 2.4M / 1.5M = 1.6: a signal. If session 20 itself were in the window (1..20: nine
    # 1.0M, ten 2.0M and 2.4M) the median would be 2.0M and the ratio 1.2.
    wn, wd = st.weights(panel(2_400_000))
    assert _held(wd) == [21] and _held(wn) == []
    # 2.2M / 1.5M = 1.47: no signal. Against the lower of the two middle values (1.0M) it
    # would be 2.2.
    wn, wd = st.weights(panel(2_200_000))
    assert _held(wd) == [] and _held(wn) == []


def test_h020_ratio_and_window_parameters_are_used():
    p = _volume_panel(*_volume_path())
    # Neighbour ratio 2.0: of 1.6, 1.51, 2.5 and 1.8 only number 26 (2.5) is above 2.0.
    wn, wd = inc.make("high_volume_down_day", {"ratio": 2.0}).weights(p)
    assert _held(wd) == [27] and _held(wn) == []
    # Neighbour window 60: "A volume ratio needs 20 earlier sessions of volume (60 for that
    # neighbour)". The path has only 58 sessions.
    wn, wd = inc.make("high_volume_down_day", {"window": 60}).weights(p)
    assert _held(wd) == [] and _held(wn) == []
    # A window of 5 (the median is then the middle one of five; every window below has at
    # least three 1.0M sessions, so it is 1.0M). Now 11 and 19 have enough earlier volumes
    # (ratio 5.0 each); 20 (1.6), 25 (1.51) and 26 (2.5) are signals as before; 23 is still
    # exactly 1.5; the zero at 34 now blocks only 34..39, so 37 is still no signal but 54
    # (4.0) is one, and so is 55 (1.8). Signals 11, 19, 20, 25, 26, 54, 55.
    wn, wd = inc.make("high_volume_down_day", {"window": 5}).weights(p)
    assert _held(wd) == [12, 20, 21, 26, 27, 55, 56] and _held(wn) == []


# The twin panel: 82 sessions from 2019-11-01 to 2020-03-02. Numbers 0..40 are in 2019 and
# 41..81 in 2020. Closes alternate 101 (even) and 100 (odd), so the odd sessions are the
# down days. Volume is 1.0M, except 2.0M on the strategy's five signals (23 and 31 in 2019;
# 45, 73 and 77 in 2020) and zero on number 50.
#
# The card's pool: "every session t in the test period that is a down day, has a defined
# volume ratio, and is followed by a session t+1 that is also in the test period".
#   2019: odd sessions 21..39 (1..19 have fewer than 20 earlier volumes)
#   2020: odd sessions 41..49 and 71..79 (51..69 have number 50's zero volume in their
#         window; 81 is a down day with a defined ratio, but no session follows it)
TWIN_SIGNALS = [23, 31, 45, 73, 77]
POOL_2019 = [21, 23, 25, 27, 29, 31, 33, 35, 37, 39]
POOL_2020 = [41, 43, 45, 47, 49, 71, 73, 75, 77, 79]


def _twin_panel(year_end_signal: bool = False, final_session_signal: bool = False):
    sessions = cal.sessions("2019-11-01", "2020-03-02")
    assert len(sessions) == 82 and int((sessions.year == 2019).sum()) == 41       # the hand count above
    c = [101.0 if i % 2 == 0 else 100.0 for i in range(82)]
    v = [float(M)] * 82
    for t in TWIN_SIGNALS:
        v[t] = 2_000_000.0
    v[50] = 0.0
    if year_end_signal:                                         # number 40 is 2019-12-31
        c[40], v[40] = 99.5, 2_000_000.0
    if final_session_signal:                                    # number 81 is already a down day
        v[81] = 2_000_000.0
    return _volume_panel(c, v, sessions)


def test_h020_twin_holds_after_other_down_days_of_the_same_year():
    p = _twin_panel()
    st = inc.make("high_volume_down_day")
    wn, wd = st.weights(p)
    assert _held(wd) == [t + 1 for t in TWIN_SIGNALS] == [24, 32, 46, 74, 78] and _held(wn) == []
    own_years = Counter(int(p.sessions[s].year) for s in _held(wd))
    assert own_years == {2019: 2, 2020: 3}

    rng = np.random.default_rng(2000)
    drawn = Counter()
    twins = set()
    for _ in range(300):
        tn, td = st.null_weights(p, rng)
        assert list(td.columns) == ["SPY"] and td.index.equals(p.sessions) and tn.index.equals(p.sessions)
        assert _values(tn, td) <= {0.0, 1.0}
        assert _held(tn) == []                                  # "the same hold rule": day segments only
        # as many held day segments in each calendar year as the strategy has
        assert Counter(int(p.sessions[s].year) for s in _held(td)) == own_years
        after = [s - 1 for s in _held(td)]                      # the session each twin trade follows
        # every twin trade follows a down day with a defined volume ratio
        assert set(after) <= set(POOL_2019) | set(POOL_2020), after
        # n(2019) = 2 and n(2020) = 3, drawn without replacement inside each year
        assert len([t for t in after if t in POOL_2019]) == 2, after
        assert len([t for t in after if t in POOL_2020]) == 3, after
        drawn.update(after)
        twins.add(tuple(after))
    assert len(twins) > 1                                       # twins differ across draws
    assert any(t != tuple(TWIN_SIGNALS) for t in twins)
    # "uniformly at random ... The strategy's own signals are part of the pool": every pool
    # session is drawn sooner or later, the strategy's own five included. A fair draw picks
    # a 2019 session 60 times in 300 and a 2020 session 90 times; the bounds are loose.
    assert set(drawn) == set(POOL_2019) | set(POOL_2020)
    assert all(25 <= drawn[t] <= 100 for t in POOL_2019), sorted(drawn.items())
    assert all(50 <= drawn[t] <= 135 for t in POOL_2020), sorted(drawn.items())

    # The open_to_open neighbour: each twin day is followed by its night, as the strategy's.
    st = inc.make("high_volume_down_day", {"hold": "open_to_open"})
    rng = np.random.default_rng(2001)
    for _ in range(40):
        tn, td = st.null_weights(p, rng)
        after = [s - 1 for s in _held(td)]
        assert set(after) <= set(POOL_2019) | set(POOL_2020), after
        assert len([t for t in after if t in POOL_2019]) == 2 and len([t for t in after if t in POOL_2020]) == 3
        assert _held(tn) == [t + 2 for t in after]              # night[t+2] after day[t+1]
        assert _values(tn, td) <= {0.0, 1.0}


def test_h020_twin_counts_a_signal_in_the_year_of_its_own_session():
    # "For each calendar year y, let n(y) be the number of strategy signals with t in year y.
    # A twin draws n(y) sessions ... from the pool sessions of year y". Here the last
    # session of 2019 (number 40) is a signal too; its held day (41) is the first session of
    # 2020. It belongs to 2019: n(2019) = 3 and n(2020) = 3. Number 41 now follows a lower
    # close, so it is no longer a down day and leaves the 2020 pool; number 40 joins 2019's.
    p = _twin_panel(year_end_signal=True)
    st = inc.make("high_volume_down_day")
    wn, wd = st.weights(p)
    assert _held(wd) == [24, 32, 41, 46, 74, 78] and _held(wn) == []
    pool_2019 = POOL_2019 + [40]
    pool_2020 = [t for t in POOL_2020 if t != 41]
    rng = np.random.default_rng(2002)
    for _ in range(100):
        tn, td = st.null_weights(p, rng)
        after = [s - 1 for s in _held(td)]
        assert set(after) <= set(pool_2019) | set(pool_2020), after
        assert len([t for t in after if t in pool_2019]) == 3, after
        assert len([t for t in after if t in pool_2020]) == 3, after
        assert _held(tn) == []


def test_h020_twin_leaves_out_a_signal_on_the_final_session():
    # The pool needs "a session t+1 that is also in the test period", and for the strategy
    # "A signal on 2021-12-31 would trade on the first lockbox session; it is not part of
    # the pre-lockbox test." Here the final session (number 81, a down day) has 2.0M volume,
    # so it is a signal with no day[82] to hold. The strategy still holds five day segments,
    # and so must every twin: two after 2019 sessions and three after 2020 sessions.
    p = _twin_panel(final_session_signal=True)
    st = inc.make("high_volume_down_day")
    wn, wd = st.weights(p)
    assert _held(wd) == [24, 32, 46, 74, 78] and _held(wn) == []
    rng = np.random.default_rng(2003)
    for _ in range(100):
        tn, td = st.null_weights(p, rng)
        after = [s - 1 for s in _held(td)]
        assert set(after) <= set(POOL_2019) | set(POOL_2020), after
        assert len([t for t in after if t in POOL_2019]) == 2, after
        assert len([t for t in after if t in POOL_2020]) == 3, after


# ====================================================== every declared setting: leak test

def test_h017_every_declared_setting_passes_the_leak_test():
    p = random_panel(end="2003-12-31", symbols=("SPY", "QQQ"), seed=17)
    for params, near_close in (({}, True), ({"timing": "open"}, False), ({"k": 1.5}, True), ({"symbol": "QQQ"}, True)):
        st = inc.make("band_reversion", params)
        assert st.near_close_proxy is near_close, params
        out = leak.check(st, p, n_dates=6)
        assert out["ok"], (params, out["failures"])
        wn, wd = st.weights(p)
        assert _values(wn, wd) == {0.0, 1.0}, params            # it trades, and only at 0 or 100%


def test_h018_every_declared_setting_passes_the_leak_test():
    p = random_panel(end="2003-12-31", symbols=SECTORS, seed=18)
    for params, near_close in (({}, True), ({"timing": "open"}, False), ({"k": 1.5}, True), ({"max_slots": 9}, True)):
        st = inc.make("sector_band_reversion", params)
        assert st.near_close_proxy is near_close, params
        out = leak.check(st, p, n_dates=6)
        assert out["ok"], (params, out["failures"])
        wn, wd = st.weights(p)
        assert wd.to_numpy().sum() > 0, params
        assert wd.to_numpy().min() >= 0 and wd.sum(axis=1).max() <= 1.0 + 1e-12, params


def test_h019_every_declared_setting_passes_the_leak_test():
    p = random_panel(end="2003-12-31", symbols=("SPY", "QQQ"), seed=19)
    for params, near_close in (({}, True), ({"lag": 1}, False), ({"weights": [1, 1, 1, 1]}, True), ({"symbol": "QQQ"}, True)):
        st = inc.make("weighted_reversal_index", params)
        assert st.near_close_proxy is near_close, params
        out = leak.check(st, p, n_dates=6)
        assert out["ok"], (params, out["failures"])
        wn, wd = st.weights(p)
        assert _values(wn, wd) == {0.0, 1.0}, params
        sym = params.get("symbol", "SPY")
        assert (wn[sym] == wd[sym]).all(), params               # whole sessions: "The open is never traded."


def test_h020_every_declared_setting_passes_the_leak_test():
    p = random_panel(end="2003-12-31", symbols=("SPY",), seed=20)
    rng = np.random.default_rng(2020)                           # a random volume table
    shares = np.round(rng.lognormal(mean=np.log(1e6), sigma=0.5, size=p.fields["c"].shape))
    p.fields["v"] = pd.DataFrame(shares, index=p.sessions, columns=p.fields["c"].columns)
    for params in ({}, {"ratio": 2.0}, {"window": 60}, {"hold": "open_to_open"}):
        st = inc.make("high_volume_down_day", params)
        assert st.near_close_proxy is False, params
        out = leak.check(st, p, n_dates=6)
        assert out["ok"], (params, out["failures"])
        wn, wd = st.weights(p)
        assert _values(wn, wd) == {0.0, 1.0}, params
        if params.get("hold") != "open_to_open":
            assert wn.to_numpy().sum() == 0, params             # "every night weight is zero"


@pytest.mark.parametrize("name", ["band_reversion", "sector_band_reversion", "weighted_reversal_index",
                                  "high_volume_down_day"])
def test_an_unknown_parameter_is_rejected(name):
    with pytest.raises(ValueError):
        inc.make(name, {"not_a_parameter": 1})
