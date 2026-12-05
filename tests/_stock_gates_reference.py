"""A reference implementation of the stock gates and of the no-edge stock rule, and mutants of both, for
tests/test_stock_gates_spec.py. Tests only: qlab never imports this file. Paper research only.

Written 2026-12-04 from research/drafts/stock-gates/SPEC.md (sections 1 and 5) and APPROVED.md alone, before the
real code existed and without reading the builder's branch. The reference exists so that the spec cases can be shown
to have teeth before the real code arrives: every case must pass on the reference, and every mutant (one plausible
misreading or slip each) must fail at least one case.

The fund gates are taken from qlab/research/gates.py as it was at the base commit (BASE_SHA, read with `git show`),
never from the module under test, so that a change to the fund gates on the builder's branch cannot hide itself.
"""
from __future__ import annotations

import functools
import math
import numbers
import subprocess
import types
from pathlib import Path

import numpy as np
import pandas as pd

from qlab.stocks.base import StockStrategy

ROOT = Path(__file__).resolve().parents[1]
BASE_SHA = "212f73b63be1f4185c5562dc021c299c2701c9f7"      # main when the SPEC was committed
GATES_PATH = "qlab/research/gates.py"
ORDER = ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9")


# ====================================================================================================== the base file
@functools.lru_cache(maxsize=None)
def base_source() -> str:
    """qlab/research/gates.py at the base commit."""
    out = subprocess.run(["git", "-C", str(ROOT), "show", f"{BASE_SHA}:{GATES_PATH}"], capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"cannot read {GATES_PATH} at {BASE_SHA[:7]}: {out.stderr.strip()}")
    return out.stdout


def module_from_source(src: str, name: str) -> types.ModuleType:
    mod = types.ModuleType(name)
    mod.__file__ = f"<{name}>"
    exec(compile(src, f"<{name}>", "exec"), mod.__dict__)
    return mod


@functools.lru_cache(maxsize=None)
def base_gates() -> types.ModuleType:
    """The fund gates exactly as they were before the stock gates: the oracle for G0, G2-G4, G6-G9 and for
    'the fund gates unchanged'."""
    return module_from_source(base_source(), "gates_at_base")


@functools.lru_cache(maxsize=None)
def edited_base(old: str, new: str) -> types.ModuleType:
    """The base file with one text edit (for mutants that change a fund gate)."""
    src = base_source()
    if src.count(old) != 1:
        raise AssertionError(f"a mutant's edit {old!r} must match the base file exactly once")
    return module_from_source(src.replace(old, new), "gates_edited")


def _pct(x, digits: int = 2) -> str:
    try:
        return f"{float(x):.{digits}%}"
    except (TypeError, ValueError):
        return "n/a"


def _real(x) -> bool:
    return isinstance(x, numbers.Real) and not isinstance(x, bool)


# ====================================================================================================== the reference
class StockGatesReference:
    """SPEC section 1, read literally. An instance looks like the module qlab.research.gates: the fund functions and
    constants of the base file, plus stock_halves, pre_lockbox_stocks, replication_stocks and verdict_replication."""

    STOCK_LAST_PRE_LOCKBOX = "2021-12-31"
    STOCK_SPLITS = {2016: ("2018-12-31", "2019-01-01"), 2017: ("2019-12-31", "2020-01-01")}
    REPLICATION_BAND = (201, 400)
    G1_NAME = "Enough history (stocks)"
    G5_NAME = "Stable through time (stocks)"
    R_NAMES = ("Makes money after costs on ranks 201-400", "Beats its coin-flip twins on ranks 201-400",
               "The rule unchanged since its lockbox look")
    ORDER = ORDER
    public_edit: tuple[str, str] | None = None        # an edit of the base that the public fund functions see
    stock_fund_edit: tuple[str, str] | None = None    # an edit that only the stock function's fund gates see

    def __init__(self):
        public = edited_base(*self.public_edit) if self.public_edit else base_gates()
        for name in dir(public):
            if name.isupper():
                setattr(self, name, getattr(public, name))
        self.pre_lockbox = public.pre_lockbox
        self.verdict_pre_lockbox = public.verdict_pre_lockbox
        self.lockbox = public.lockbox
        self._g = public._g
        self._num = public._num
        self.inner = edited_base(*self.stock_fund_edit) if self.stock_fund_edit else public

    def __repr__(self) -> str:
        return type(self).__name__

    # ---------------------------------------------------------------- the halves
    def stock_halves(self, first_scoreable):
        day = pd.Timestamp(first_scoreable)               # str "YYYY-MM-DD", datetime.date or pandas.Timestamp
        if pd.isna(day) or day.year not in self.STOCK_SPLITS:
            raise ValueError(f"the owner's ruling covers first scoreable sessions in 2016 and 2017, "
                             f"not {first_scoreable!r}")
        end_first, start_second = self.STOCK_SPLITS[day.year]
        return ((day.strftime("%Y-%m-%d"), end_first), (start_second, self.STOCK_LAST_PRE_LOCKBOX))

    # ---------------------------------------------------------------- G1 (stocks)
    def g1_trades_ok(self, m) -> bool:
        t = m.get("trades")
        return t is not None and t >= self.MIN_TRADES

    def g1_start_ok(self, ev, m) -> bool:
        start = ev.get("first_scoreable")
        return start is not None and m.get("first") == start

    def g1_end_ok(self, m) -> bool:
        return m.get("last") == self.STOCK_LAST_PRE_LOCKBOX

    def g1_extra_ok(self, m) -> bool:
        return True                                       # no years condition

    def g1_passed(self, ev):
        m = ev.get("metrics") or {}
        return self.g1_trades_ok(m) and self.g1_start_ok(ev, m) and self.g1_end_ok(m) and self.g1_extra_ok(m)

    def g1(self, ev) -> dict:
        m = ev.get("metrics") or {}
        value = f"{m.get('trades', 'no count of')} trades from {m.get('first', '?')} to {m.get('last', '?')}"
        need = (f">= {self.MIN_TRADES} trades from the first scoreable session ({ev.get('first_scoreable', '?')}) "
                f"to {self.STOCK_LAST_PRE_LOCKBOX}")
        return self._g("G1", self.G1_NAME, self.g1_passed(ev), value, need)

    # ---------------------------------------------------------------- G5 (stocks)
    def _halves(self, ev):
        sl = ev.get("slices") or {}
        return sl.get("first_half") or {}, sl.get("second_half") or {}

    def g5_halves_ok(self, ev) -> bool:
        h1, h2 = self._halves(ev)
        try:
            want = self.stock_halves(ev["first_scoreable"])
        except Exception:                                 # noqa: BLE001 - "if stock_halves raises, G5 fails"
            return False
        return ((h1.get("from"), h1.get("to")), (h2.get("from"), h2.get("to"))) == want

    def g5_half_positive(self, h) -> bool:
        x = h.get("mean_excess_annual")
        return _real(x) and x > 0                         # NaN compares False

    def g5_means_ok(self, ev) -> bool:
        h1, h2 = self._halves(ev)
        return self.g5_half_positive(h1) and self.g5_half_positive(h2)

    def g5_years_ok(self, m) -> bool:
        x = m.get("share_positive_years")
        return x is not None and x >= self.MIN_POSITIVE_YEARS

    def g5_top_ok(self, m) -> bool:
        x = m.get("top_year_share_of_pnl")
        return _real(x) and math.isfinite(x) and x <= self.MAX_TOP_YEAR_SHARE

    def g5_passed(self, ev):
        m = ev.get("metrics") or {}
        return self.g5_halves_ok(ev) and self.g5_means_ok(ev) and self.g5_years_ok(m) and self.g5_top_ok(m)

    def g5(self, ev) -> dict:
        m = ev.get("metrics") or {}
        h1, h2 = self._halves(ev)
        value = (f"{h1.get('from', '?')} to {h1.get('to', '?')}: {_pct(h1.get('mean_excess_annual'))}; "
                 f"{h2.get('from', '?')} to {h2.get('to', '?')}: {_pct(h2.get('mean_excess_annual'))}; "
                 f"{_pct(m.get('share_positive_years'), 0)} of years up; top year "
                 f"{_pct(m.get('top_year_share_of_pnl'), 0)} of profit")
        need = (f"the fixed halves, both > 0, >= {self.MIN_POSITIVE_YEARS:.0%} of years up, top year "
                f"<= {self.MAX_TOP_YEAR_SHARE:.0%}")
        return self._g("G5", self.G5_NAME, self.g5_passed(ev), value, need)

    # ---------------------------------------------------------------- the fund gates and the list
    def fund_shaped(self, ev) -> dict:
        m = dict(ev.get("metrics") or {})
        for key, filler in (("trades", 0), ("years", 0.0), ("share_positive_years", None),
                            ("top_year_share_of_pnl", None)):
            m.setdefault(key, filler)                     # read only by the fund G1 and G5, which are replaced
        return {"leak": ev["leak"], "metrics": m, "twins": ev["twins"], "cost_stress": ev["cost_stress"],
                "slices": {"development": {}, "validation": {},
                           "post_publication": (ev.get("slices") or {}).get("post_publication")},
                "neighbours": ev["neighbours"], "alpha": ev["alpha"], "dsr": ev["dsr"]}

    def fund_gates(self, ev, t_hurdle) -> dict:
        return {g["gate"]: g for g in self.inner.pre_lockbox(self.fund_shaped(ev), t_hurdle)}

    def pre_lockbox_stocks(self, ev, t_hurdle):
        gates = self.fund_gates(ev, t_hurdle)
        gates["G1"], gates["G5"] = self.g1(ev), self.g5(ev)
        return [gates[code] for code in self.ORDER]

    # ---------------------------------------------------------------- the replication look
    def r1_ok(self, ev) -> bool:
        x = (ev.get("metrics") or {}).get("mean_excess_annual")
        return _real(x) and x > 0

    def r2_ok(self, ev) -> bool:
        p = (ev.get("twins") or {}).get("p_value")
        return _real(p) and p <= self.TWIN_P              # None fails; NaN compares False

    def r3_ok(self, ev) -> bool:
        a, b = ev.get("card_sha"), ev.get("lockbox_card_sha")
        return isinstance(a, str) and isinstance(b, str) and a != "" and a == b

    def replication_stocks(self, ev):
        m, tw = ev.get("metrics") or {}, ev.get("twins") or {}
        return [
            self._g("R1", self.R_NAMES[0], self.r1_ok(ev), f"{_pct(m.get('mean_excess_annual'))}/yr", "> 0"),
            self._g("R2", self.R_NAMES[1], self.r2_ok(ev), f"p = {tw.get('p_value')}", f"p <= {self.TWIN_P}"),
            self._g("R3", self.R_NAMES[2], self.r3_ok(ev),
                    f"card {ev.get('card_sha')!r}, at the lockbox look {ev.get('lockbox_card_sha')!r}", "the same"),
        ]

    def verdict_replication(self, gates):
        return "PASSED_REPLICATION" if all(g["passed"] is True for g in gates) else "FAILED_REPLICATION"


# ====================================================================================================== gate mutants
# Each is one plausible misreading of the SPEC or one slip. The docstring says which.
class G1TradesStrictlyAbove(StockGatesReference):
    """G1 counts with > instead of >=: 60 trades fail."""
    def g1_trades_ok(self, m):
        t = m.get("trades")
        return t is not None and t > self.MIN_TRADES


class G1KeepsTenYears(StockGatesReference):
    """G1 keeps the fund's 10-year condition."""
    def g1_extra_ok(self, m):
        return m.get("years", 0) >= self.MIN_YEARS


class G1IgnoresStart(StockGatesReference):
    """G1 does not check that the stretch starts at the first scoreable session."""
    def g1_start_ok(self, ev, m):
        return True


class G1IgnoresEnd(StockGatesReference):
    """G1 does not check that the stretch runs to 2021-12-31."""
    def g1_end_ok(self, m):
        return True


class G1StartOnOrBefore(StockGatesReference):
    """G1 accepts a stretch that starts before the first scoreable session (<= instead of ==)."""
    def g1_start_ok(self, ev, m):
        start, first = ev.get("first_scoreable"), m.get("first")
        return start is not None and first is not None and first <= start


class G1EndOnOrAfter(StockGatesReference):
    """G1 accepts a stretch that runs into the lockbox (>= instead of ==)."""
    def g1_end_ok(self, m):
        last = m.get("last")
        return last is not None and last >= self.STOCK_LAST_PRE_LOCKBOX


class G1MissingKeyRaises(StockGatesReference):
    """G1 reads its keys with [] and raises KeyError when one is missing."""
    def g1_passed(self, ev):
        m = ev["metrics"]
        return (m["trades"] >= self.MIN_TRADES and m["first"] == ev["first_scoreable"]
                and m["last"] == self.STOCK_LAST_PRE_LOCKBOX)


class G1MissingIsNotApplicable(StockGatesReference):
    """G1 reports n/a (passed None) instead of a failure when a key is missing."""
    def g1_passed(self, ev):
        m = ev.get("metrics") or {}
        if any(k not in m for k in ("trades", "first", "last")) or "first_scoreable" not in ev:
            return None
        return super().g1_passed(ev)


class G1FundName(StockGatesReference):
    """G1 keeps the fund gate's name."""
    G1_NAME = "Enough history"


class G1NumpyBool(StockGatesReference):
    """G1's dict is built by hand with a numpy bool: verdict_pre_lockbox (`is False`) then misses the failure."""
    def g1(self, ev):
        g = super().g1(ev)
        g["passed"] = np.bool_(g["passed"])
        return g


class Halves2016SplitFor2017(StockGatesReference):
    """The 2016 split is used for a rule that starts in 2017."""
    STOCK_SPLITS = {2016: ("2018-12-31", "2019-01-01"), 2017: ("2018-12-31", "2019-01-01")}


class HalvesAnyYear(StockGatesReference):
    """stock_halves never raises: any other year gets the 2016 split."""
    def stock_halves(self, first_scoreable):
        day = pd.Timestamp(first_scoreable)
        end_first, start_second = self.STOCK_SPLITS.get(day.year, self.STOCK_SPLITS[2016])
        return ((day.strftime("%Y-%m-%d"), end_first), (start_second, self.STOCK_LAST_PRE_LOCKBOX))


class HalvesStrOfInput(StockGatesReference):
    """stock_halves returns str(first_scoreable): '2017-01-03 00:00:00' for a pandas.Timestamp."""
    def stock_halves(self, first_scoreable):
        (_, end_first), second = super().stock_halves(first_scoreable)
        return ((str(first_scoreable), end_first), second)


class HalvesAsLists(StockGatesReference):
    """stock_halves returns lists, so G5's comparison with the slices' (from, to) tuples is always False."""
    def stock_halves(self, first_scoreable):
        return [list(h) for h in super().stock_halves(first_scoreable)]


class LastSessionIsLockboxStart(StockGatesReference):
    """STOCK_LAST_PRE_LOCKBOX set to LOCKBOX_START (2022-01-01), which is no session."""
    STOCK_LAST_PRE_LOCKBOX = "2022-01-01"


class G5HalvesNotChecked(StockGatesReference):
    """G5 does not compare the slices' halves with stock_halves."""
    def g5_halves_ok(self, ev):
        return True


class G5ComparesFirstLast(StockGatesReference):
    """G5 compares each half's first and last session with stock_halves, not its nominal from and to (the second
    half's first session is 2019-01-02 or 2020-01-02, never the holiday stock_halves names)."""
    def g5_halves_ok(self, ev):
        h1, h2 = self._halves(ev)
        try:
            want = self.stock_halves(ev["first_scoreable"])
        except Exception:                                 # noqa: BLE001
            return False
        return ((h1.get("first"), h1.get("last")), (h2.get("first"), h2.get("last"))) == want


class G5HalfMeanAtLeastZero(StockGatesReference):
    """G5 accepts a half that only breaks even (>= 0)."""
    def g5_half_positive(self, h):
        x = h.get("mean_excess_annual")
        return _real(x) and x >= 0


class G5SecondHalfIgnored(StockGatesReference):
    """G5 checks only the first half's result."""
    def g5_means_ok(self, ev):
        return self.g5_half_positive(self._halves(ev)[0])


class G5YearsUpStrictlyAbove(StockGatesReference):
    """G5 asks for more than 55% of years up (> instead of >=)."""
    def g5_years_ok(self, m):
        x = m.get("share_positive_years")
        return x is not None and x > self.MIN_POSITIVE_YEARS


class G5TopYearStrictlyBelow(StockGatesReference):
    """G5 asks for a top year below 40% (< instead of <=)."""
    def g5_top_ok(self, m):
        x = m.get("top_year_share_of_pnl")
        return _real(x) and math.isfinite(x) and x < self.MAX_TOP_YEAR_SHARE


class G5NanTopPasses(StockGatesReference):
    """G5 tests 'not above 40%', so a NaN top-year share (the years sum to a loss) passes."""
    def g5_top_ok(self, m):
        x = m.get("top_year_share_of_pnl")
        return x is not None and not x > self.MAX_TOP_YEAR_SHARE


class G5NoneTopPasses(StockGatesReference):
    """G5 reads a missing top-year share (None) as 0."""
    def g5_top_ok(self, m):
        return (m.get("top_year_share_of_pnl") or 0) <= self.MAX_TOP_YEAR_SHARE


class G5TopFundIdiom(StockGatesReference):
    """G5 copies the fund's `(_num(x) or 9) <= 0.40`, which fails a top-year share of exactly 0."""
    def g5_top_ok(self, m):
        return (self._num(m.get("top_year_share_of_pnl")) or 9) <= self.MAX_TOP_YEAR_SHARE


class G5RaisesOnUnsupportedYear(StockGatesReference):
    """G5 lets stock_halves' ValueError escape instead of failing."""
    def g5_halves_ok(self, ev):
        h1, h2 = self._halves(ev)
        want = self.stock_halves(ev.get("first_scoreable"))
        return ((h1.get("from"), h1.get("to")), (h2.get("from"), h2.get("to"))) == want


class G5MissingStartRaises(StockGatesReference):
    """G5 catches stock_halves' ValueError only, so a missing first_scoreable raises KeyError."""
    def g5_halves_ok(self, ev):
        h1, h2 = self._halves(ev)
        start = ev["first_scoreable"]
        try:
            want = self.stock_halves(start)
        except ValueError:
            return False
        return ((h1.get("from"), h1.get("to")), (h2.get("from"), h2.get("to"))) == want


class G5ShareNoneRaises(StockGatesReference):
    """G5 compares share_positive_years directly, so None raises TypeError."""
    def g5_years_ok(self, m):
        return m["share_positive_years"] >= self.MIN_POSITIVE_YEARS


class StockTwinsP010(StockGatesReference):
    """The stock function's G3 uses p <= 0.10."""
    stock_fund_edit = ("TWIN_P = 0.05", "TWIN_P = 0.10")


class StockG2FixedHurdle(StockGatesReference):
    """The stock function's G2 always uses the replication hurdle 2.0, ignoring t_hurdle."""
    def fund_gates(self, ev, t_hurdle):
        return super().fund_gates(ev, self.T_REPLICATION)


class StockPostPublicationDropped(StockGatesReference):
    """The stock function never passes the post-publication slice on, so G6 is always n/a."""
    def fund_shaped(self, ev):
        out = super().fund_shaped(ev)
        out["slices"]["post_publication"] = None
        return out


class StockGateOrder(StockGatesReference):
    """The stock gates are listed with G5 last."""
    ORDER = ("G0", "G1", "G2", "G3", "G4", "G6", "G7", "G8", "G9", "G5")


class StockAddsG10(StockGatesReference):
    """The stock function adds a pending G10 (the batch check), making eleven gates."""
    def pre_lockbox_stocks(self, ev, t_hurdle):
        return super().pre_lockbox_stocks(ev, t_hurdle) + [
            self._g("G10", "Batch false-discovery control", None, "pending", "q <= 0.1")]


class FundMinYearsEdited(StockGatesReference):
    """The fund threshold MIN_YEARS edited to 5 (the fund G1 changes with it)."""
    public_edit = ("MIN_YEARS = 10.0", "MIN_YEARS = 5.0")
    stock_fund_edit = ("MIN_YEARS = 10.0", "MIN_YEARS = 5.0")


class FundVerdictG5Insufficient(StockGatesReference):
    """verdict_pre_lockbox edited so that G5 (also short of history for stocks) can give INSUFFICIENT_DATA."""
    public_edit = ('if failed == ["G1"]:', 'if set(failed) <= {"G1", "G5"}:')


class R1AtLeastZero(StockGatesReference):
    """R1 accepts a result that only breaks even (>= 0)."""
    def r1_ok(self, ev):
        x = (ev.get("metrics") or {}).get("mean_excess_annual")
        return _real(x) and x >= 0


class R2StrictlyBelow(StockGatesReference):
    """R2 asks for p below 0.05 (< instead of <=)."""
    def r2_ok(self, ev):
        p = (ev.get("twins") or {}).get("p_value")
        return _real(p) and p < self.TWIN_P


class R2NanPasses(StockGatesReference):
    """R2 tests 'p not above 0.05', so a NaN p passes."""
    def r2_ok(self, ev):
        p = (ev.get("twins") or {}).get("p_value")
        return p is not None and not p > self.TWIN_P


class R2NoneRaises(StockGatesReference):
    """R2 compares p directly, so None raises TypeError."""
    def r2_ok(self, ev):
        return ev["twins"]["p_value"] <= self.TWIN_P


class R2FundIdiom(StockGatesReference):
    """R2 copies the fund G3's `(p or 1.0) <= 0.05`, which fails p = 0."""
    def r2_ok(self, ev):
        return ((ev.get("twins") or {}).get("p_value") or 1.0) <= self.TWIN_P


class R3Ignored(StockGatesReference):
    """R3 always passes."""
    def r3_ok(self, ev):
        return True


class R3EmptyMatches(StockGatesReference):
    """R3 compares the two shas without asking that they exist: two empty (or two missing) shas pass."""
    def r3_ok(self, ev):
        return ev.get("card_sha") == ev.get("lockbox_card_sha")


class VerdictReplicationAny(StockGatesReference):
    """verdict_replication passes when any gate passes."""
    def verdict_replication(self, gates):
        return "PASSED_REPLICATION" if any(g["passed"] for g in gates) else "FAILED_REPLICATION"


class VerdictReplicationTuple(StockGatesReference):
    """verdict_replication returns a (verdict, failed) tuple like verdict_pre_lockbox."""
    def verdict_replication(self, gates):
        failed = [g["gate"] for g in gates if g["passed"] is not True]
        return ("FAILED_REPLICATION" if failed else "PASSED_REPLICATION"), failed


class ReplicationBandHalfOpen(StockGatesReference):
    """REPLICATION_BAND written as a half-open range (200, 400)."""
    REPLICATION_BAND = (200, 400)


GATE_MUTANTS = [G1TradesStrictlyAbove, G1KeepsTenYears, G1IgnoresStart, G1IgnoresEnd, G1StartOnOrBefore,
                G1EndOnOrAfter, G1MissingKeyRaises, G1MissingIsNotApplicable, G1FundName, G1NumpyBool,
                Halves2016SplitFor2017, HalvesAnyYear, HalvesStrOfInput, HalvesAsLists, LastSessionIsLockboxStart,
                G5HalvesNotChecked, G5ComparesFirstLast, G5HalfMeanAtLeastZero, G5SecondHalfIgnored,
                G5YearsUpStrictlyAbove, G5TopYearStrictlyBelow, G5NanTopPasses, G5NoneTopPasses, G5TopFundIdiom,
                G5RaisesOnUnsupportedYear, G5MissingStartRaises, G5ShareNoneRaises, StockTwinsP010,
                StockG2FixedHurdle, StockPostPublicationDropped, StockGateOrder, StockAddsG10, FundMinYearsEdited,
                FundVerdictG5Insufficient, R1AtLeastZero, R2StrictlyBelow, R2NanPasses, R2NoneRaises, R2FundIdiom,
                R3Ignored, R3EmptyMatches, VerdictReplicationAny, VerdictReplicationTuple, ReplicationBandHalfOpen]


# ================================================================================================== the no-edge rule
class RandomStockWindowsReference(StockStrategy):
    """SPEC section 5, read literally: for session d, numpy.random.default_rng([seed, d]) draws a Poisson count of
    windows (mean windows_per_year / 252) and, for each, a holding length uniform in 1..hold_max and u uniform in
    [0, 1). At the close of d each window buys the key at position floor(u x n) among the n keys in the universe that
    have traded by 15:30 and are not held, in key-name order; it sells at the close of d + length. 1/places each;
    a window finding every place taken is skipped. (This reference sells first at each close, so a key or a place
    freed at a close can be used at that close; the tests do not depend on that choice.)"""

    name = "reference_random_stock_windows"
    version = "1"
    defaults = {"seed": 0, "windows_per_year": 252, "hold_max": 5, "places": 20, "bar_minutes": 30}

    def __init__(self, **params):
        super().__init__(**params)
        self.bar_minutes = int(self.params["bar_minutes"])

    def traded(self, panel) -> np.ndarray:
        """D x K: a trade (a finite bar close) in a bar that ends by the decision's cut (15:30, or 12:30 on an early
        close): the bars before close_bars()."""
        cb = panel.close_bars()
        by_1530 = np.arange(panel.c.shape[1])[None, :] < cb[:, None]
        return (np.isfinite(panel.c) & by_1530[:, :, None]).any(axis=1)

    def eligible(self, panel) -> np.ndarray:
        return (np.asarray(panel.U) == 1) & self.traded(panel)

    def order(self, panel) -> np.ndarray:
        return np.argsort(np.array(panel.keys, dtype=object), kind="stable")

    def rate(self) -> float:
        return float(self.params["windows_per_year"]) / 252.0

    def length(self, rng) -> int:
        return int(rng.integers(1, int(self.params["hold_max"]) + 1))

    def generator(self, panel, d: int):
        return np.random.default_rng([int(self.params["seed"]), int(d)])

    def pick(self, cand: list[int], u: float) -> int:
        return cand[int(math.floor(u * len(cand)))]       # position floor(u x n) in key-name order

    def windows(self, panel, d: int) -> list[tuple[int, float]]:
        rng = self.generator(panel, d)
        out = []
        for _ in range(int(rng.poisson(self.rate()))):
            h = self.length(rng)
            out.append((h, float(rng.random())))
        return out

    def weights(self, panel):
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D == 0 or K == 0:
            return W, N
        ok = self.eligible(panel)
        order = self.order(panel)
        places = int(self.params["places"])
        until = np.full(K, -1, dtype=np.int64)            # >= 0 while held: the session at whose close it is sold
        for d in range(D):
            until[until == d] = -1                        # sold in today's closing auction
            for h, u in self.windows(panel, d):
                held = until >= 0
                if int(held.sum()) >= places:
                    continue                              # every place taken: the window is skipped
                cand = [int(k) for k in order if ok[d, k] and not held[k]]
                if not cand:
                    continue
                until[self.pick(cand, u)] = d + h
            N[d] = np.where(until >= 0, 1.0 / places, 0.0)
        if D > 1:
            W[1:] = N[:-1, None, :]
            W[np.arange(B)[None, :] >= np.asarray(panel.n_bars)[:, None]] = 0.0
        return W, N


class RandomStockWindowsSellsLast(RandomStockWindowsReference):
    """The other reading of what the SPEC leaves open (reading S15 of the tests): at a close, the windows are filled
    before the day's sales, so a key sold at that close is still "held" and its place still taken. Not a mutant:
    every RW case must pass on it too."""

    def weights(self, panel):
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D == 0 or K == 0:
            return W, N
        ok = self.eligible(panel)
        order = self.order(panel)
        places = int(self.params["places"])
        until = np.full(K, -1, dtype=np.int64)
        for d in range(D):
            for h, u in self.windows(panel, d):
                held = until >= 0
                if int(held.sum()) >= places:
                    continue
                cand = [int(k) for k in order if ok[d, k] and not held[k]]
                if not cand:
                    continue
                until[self.pick(cand, u)] = d + h
            until[until == d] = -1                        # sold in today's closing auction, after the purchases
            N[d] = np.where(until >= 0, 1.0 / places, 0.0)
        if D > 1:
            W[1:] = N[:-1, None, :]
            W[np.arange(B)[None, :] >= np.asarray(panel.n_bars)[:, None]] = 0.0
        return W, N


class RandomStockWindowsNoLastSessionBuy(RandomStockWindowsReference):
    """Another open point (reading S15): no window is filled at the panel's last close, whose sale session is not on
    the panel. Not a mutant: every RW case must pass on it too."""

    def windows(self, panel, d):
        return [] if d == len(panel.days) - 1 else super().windows(panel, d)


RW_READINGS = [RandomStockWindowsReference, RandomStockWindowsSellsLast, RandomStockWindowsNoLastSessionBuy]


class RWPeeksAtTomorrow(RandomStockWindowsReference):
    """Looks ahead: buys only keys whose next official close is above today's."""
    def eligible(self, panel):
        ok = super().eligible(panel)
        C = np.asarray(panel.C)
        up = np.ones(ok.shape, dtype=bool)
        with np.errstate(invalid="ignore"):
            up[:-1] = C[1:] > C[:-1]
        return ok & up


class RWIgnoresUniverse(RandomStockWindowsReference):
    """Buys any key that traded by 15:30, in the universe or not."""
    def eligible(self, panel):
        return self.traded(panel)


class RWTradedByTheClose(RandomStockWindowsReference):
    """Counts a trade in any bar of the day, including the last one (after 15:30)."""
    def traded(self, panel):
        inside = np.arange(panel.c.shape[1])[None, :] < np.asarray(panel.n_bars)[:, None]
        return (np.isfinite(panel.c) & inside[:, :, None]).any(axis=1)


class RWTradedBy1530WallClock(RandomStockWindowsReference):
    """Reads "by 15:30" as wall-clock time, so on an early close (13:00) every bar counts, the one after the 12:30
    cut included."""
    def traded(self, panel):
        nb = np.asarray(panel.n_bars)
        cut = np.minimum(nb, 12)                              # bars ending by 15:30 on a full day; all on a short one
        by = np.arange(panel.c.shape[1])[None, :] < cut[:, None]
        return (np.isfinite(panel.c) & by[:, :, None]).any(axis=1)


class RWColumnOrder(RandomStockWindowsReference):
    """Orders the candidates by column, not by key name."""
    def order(self, panel):
        return np.arange(len(panel.keys))


class RWRatePer365(RandomStockWindowsReference):
    """Draws windows_per_year / 365 windows a session."""
    def rate(self):
        return float(self.params["windows_per_year"]) / 365.0


class RWHoldExclusive(RandomStockWindowsReference):
    """Draws holding lengths from 1 to hold_max - 1 (numpy's exclusive upper bound)."""
    def length(self, rng):
        return int(rng.integers(1, max(2, int(self.params["hold_max"]))))


class RWSeededByDate(RandomStockWindowsReference):
    """Seeds each session's generator with its date, not its position on the panel."""
    def generator(self, panel, d):
        return np.random.default_rng([int(self.params["seed"]), int(pd.Timestamp(panel.days[d]).toordinal())])


class RWSameDrawsEverySession(RandomStockWindowsReference):
    """Makes each session's generator from the seed alone, so every session draws the same windows."""
    def generator(self, panel, d):
        return np.random.default_rng(int(self.params["seed"]))


class RWNeverLastCandidate(RandomStockWindowsReference):
    """Takes position floor(u x (n - 1)), so the last candidate in name order is never bought."""
    def pick(self, cand, u):
        return cand[int(math.floor(u * (len(cand) - 1)))]


class RWSameSessionRepick(RandomStockWindowsReference):
    """Fills the session's windows from the keys held before the session, so a later window can pick the key an
    earlier window of the same session just bought (they are not filled one after another)."""
    def weights(self, panel):
        D, B, K = panel.o.shape
        W, N = self._zeros(panel)
        if D == 0 or K == 0:
            return W, N
        ok = self.eligible(panel)
        order = self.order(panel)
        places = int(self.params["places"])
        until = np.full(K, -1, dtype=np.int64)
        for d in range(D):
            until[until == d] = -1
            before = until >= 0                           # the holdings before today's windows, never updated
            for h, u in self.windows(panel, d):
                if int((until >= 0).sum()) >= places:
                    continue
                cand = [int(k) for k in order if ok[d, k] and not before[k]]
                if not cand:
                    continue
                k = self.pick(cand, u)
                until[k] = max(until[k], d + h)
            N[d] = np.where(until >= 0, 1.0 / places, 0.0)
        if D > 1:
            W[1:] = N[:-1, None, :]
            W[np.arange(B)[None, :] >= np.asarray(panel.n_bars)[:, None]] = 0.0
        return W, N


RW_MUTANTS = [RWPeeksAtTomorrow, RWIgnoresUniverse, RWTradedByTheClose, RWTradedBy1530WallClock, RWColumnOrder,
              RWRatePer365, RWHoldExclusive, RWSeededByDate, RWSameDrawsEverySession, RWNeverLastCandidate,
              RWSameSessionRepick]
