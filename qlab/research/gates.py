"""The gates. Thresholds live here and nowhere else.

Changing a threshold changes the meaning of every past verdict. Do not edit one to
let a strategy through; a change needs the owner's say-so, a note in
RESEARCH_LOG.md, and a re-run of the noise test (qlab noise-test).

Gates v2 (2026-12-12). The owner approved a second gate set (research/drafts/stack-1/RULES-V2.md;
his words in APPROVED.md beside it). A card opts in with `gates: v2` in its header; a card without
the field is judged by v1, as every card and verdict before it was. v2 changes two gates and
nothing else: G2 passes on a positive mean after costs, with no t-hurdle (the t is still shown),
and G8 is computed and shown but is not a gate (passed None, so it never decides a verdict). Every
other gate, G10, the lockbox (L1-L3), the stock replication look (R1-R3) and every threshold are
the same in both sets. pre_lockbox_funds and pre_lockbox_stocks take gates_version ("v1" by
default); pre_lockbox itself stays v1's fund gates, untouched. v2 is in force only after fresh v2
noise tests pass at 5% or less: funds and stocks (qlab noise-test --gates v2, with and without
--stocks) and stacks.
"""
from __future__ import annotations

import datetime as _dt
import math
import re as _re

MIN_TRADES = 60
MIN_YEARS = 10.0
T_REPLICATION = 2.0
T_NOVEL = 3.0
TWIN_P = 0.05
COST_STRESS = 2.0
MIN_POSITIVE_YEARS = 0.55
MAX_TOP_YEAR_SHARE = 0.40
NEIGHBOUR_MEDIAN_RATIO = 0.50
ALPHA_T = 2.0
DSR_MIN = 0.95
FDR_Q = 0.10
LOCKBOX_DD_MULT = 1.5


def _g(code: str, name: str, passed, value, need: str, note: str = "") -> dict:
    return {"gate": code, "name": name, "passed": None if passed is None else bool(passed),
            "value": value, "need": need, "note": note}


def _num(x) -> float | None:
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else float(x)


def pre_lockbox(ev: dict, t_hurdle: float) -> list[dict]:
    m = ev["metrics"]
    gates = [
        _g("G0", "No look-ahead (scramble test)", ev["leak"]["ok"], ev["leak"]["dates_tested"],
           "decisions unchanged when the future is scrambled or blanked", "; ".join(ev["leak"]["failures"][:2])),
        _g("G1", "Enough history", m["trades"] >= MIN_TRADES and m["years"] >= MIN_YEARS,
           f"{m['trades']} trades, {m['years']} years", f">= {MIN_TRADES} trades and >= {MIN_YEARS:.0f} years"),
        _g("G2", "Positive after costs, beyond chance", m["mean_excess_annual"] > 0 and (m["t_hac"] or 0) >= t_hurdle,
           f"mean {m['mean_excess_annual']:.2%}/yr, t = {m['t_hac']:.2f}", f"mean > 0 and t >= {t_hurdle:.1f}"),
        _g("G3", "Beats its coin-flip twins", (ev["twins"].get("p_value") or 1.0) <= TWIN_P,
           f"p = {ev['twins'].get('p_value', float('nan')):.4f} ({ev['twins'].get('kind', '?')})", f"p <= {TWIN_P}"),
        _g("G4", "Survives doubled costs", ev["cost_stress"]["mean_excess_annual"] > 0,
           f"{ev['cost_stress']['mean_excess_annual']:.2%}/yr at {COST_STRESS:.0f}x costs", "> 0"),
        _g("G5", "Stable through time",
           ev["slices"]["development"].get("mean_excess_annual", -1) > 0
           and ev["slices"]["validation"].get("mean_excess_annual", -1) > 0
           and (m["share_positive_years"] or 0) >= MIN_POSITIVE_YEARS
           and (_num(m["top_year_share_of_pnl"]) or 9) <= MAX_TOP_YEAR_SHARE,
           f"dev {ev['slices']['development'].get('mean_excess_annual', float('nan')):.2%}, "
           f"val {ev['slices']['validation'].get('mean_excess_annual', float('nan')):.2%}, "
           f"{(m['share_positive_years'] or 0):.0%} of years up, top year {(_num(m['top_year_share_of_pnl']) or float('nan')):.0%} of profit",
           f"both periods > 0, >= {MIN_POSITIVE_YEARS:.0%} of years up, top year <= {MAX_TOP_YEAR_SHARE:.0%}"),
    ]
    post = ev["slices"].get("post_publication")
    if post is None:
        gates.append(_g("G6", "Holds after the source paper's sample", None, "n/a",
                        "> 0", "paper's sample ends inside the lockbox; checked there"))
    else:
        gates.append(_g("G6", "Holds after the source paper's sample", post.get("mean_excess_annual", -1) > 0,
                        f"{post.get('mean_excess_annual', float('nan')):.2%}/yr over {post.get('years', 0)} years (t = {post.get('t_hac', float('nan')):.2f})", "> 0"))
    nb = ev["neighbours"]
    if nb:
        means = sorted(n["mean_excess_annual"] for n in nb)
        median = means[len(means) // 2] if len(means) % 2 else 0.5 * (means[len(means) // 2 - 1] + means[len(means) // 2])
        ok = all(v > 0 for v in means) and median >= NEIGHBOUR_MEDIAN_RATIO * m["mean_excess_annual"]
        gates.append(_g("G7", "Neighbouring settings agree", ok,
                        ", ".join(f"{n['label']}: {n['mean_excess_annual']:.2%}" for n in nb),
                        f"all > 0 and median >= {NEIGHBOUR_MEDIAN_RATIO:.0%} of baseline"))
    else:
        gates.append(_g("G7", "Neighbouring settings agree", None, "n/a", "no neighbours declared"))
    a = ev["alpha"]
    gates.append(_g("G8", "More than a stake in the market", a["alpha_annual"] > 0 and (a["alpha_t"] or 0) >= ALPHA_T,
                    f"alpha {a['alpha_annual']:.2%}/yr, t = {a['alpha_t']:.2f}, beta {a['betas']}", f"alpha t >= {ALPHA_T:.1f}"))
    gates.append(_g("G9", "Deflated Sharpe Ratio", (ev["dsr"]["family"] or 0) >= DSR_MIN,
                    f"{ev['dsr']['family']:.3f} with {ev['dsr']['n_family']} trials in the family "
                    f"({ev['dsr']['lab']:.3f} against all {ev['dsr']['n_lab']} lab trials)", f">= {DSR_MIN}"))
    return gates


def verdict_pre_lockbox(gates: list[dict]) -> tuple[str, list[str]]:
    failed = [g["gate"] for g in gates if g["passed"] is False]
    if not failed:
        return "PASSED_GATES_PENDING_FDR", []
    if failed == ["G1"]:
        return "INSUFFICIENT_DATA", failed
    return "REJECTED", failed


def lockbox(ev: dict, pre_max_dd: float) -> list[dict]:
    m = ev["metrics"]
    tw = ev["twins"]
    return [
        _g("L1", "Still positive after costs", m["mean_excess_annual"] > 0,
           f"{m['mean_excess_annual']:.2%}/yr (t = {m['t_hac']:.2f}) over {m['years']} years", "> 0"),
        _g("L2", "Beats its median coin-flip twin", (tw.get("percentile") or 0) >= 50.0,
           f"better than {tw.get('percentile', float('nan')):.0f}% of twins ({tw.get('kind', '?')})", ">= 50%"),
        _g("L3", "Drawdown in line with history", m["max_drawdown"] <= LOCKBOX_DD_MULT * pre_max_dd,
           f"{m['max_drawdown']:.1%} vs {pre_max_dd:.1%} before", f"<= {LOCKBOX_DD_MULT}x pre-lockbox worst"),
    ]


# ------------------------------------------------------------------ gates v2 (2026-12-12; the module docstring)
# v2 is applied to what the v1 functions return, never inside them: the text of pre_lockbox, verdict_pre_lockbox,
# lockbox, _g, _num and the constants above is pinned by tests (test_stock_gates_spec.py, test_stock_gates_build.py),
# so a v1 gate is always the v1 code's own.
GATES_VERSIONS = ("v1", "v2")                   # the gate sets; a card writes `gates: v2` or nothing (cards.py)
GATES_REPORT_ONLY = {"v1": (), "v2": ("G8",)}   # computed and shown, never deciding (passed None)
V2_G2_NAME = "Positive after costs"
V2_G2_NEED = "mean > 0 (v2: no t-hurdle)"
V2_REPORT_ONLY_NOTE = "v2: reported, not a gate"
GATES_VERSION_NOTES = {
    "v1": "v1, the gates as first written (G2 needs t at or above the card's hurdle; G8 is a gate)",
    "v2": ("v2, approved by the owner on 2026-12-12 (research/drafts/stack-1/RULES-V2.md): G2 needs only a positive "
           "mean after costs, with no t-hurdle; G8 is reported, not a gate (n/a in the table); every other gate and "
           "every threshold is v1's"),
}


def check_gates_version(gates_version) -> str:
    """gates_version itself when it names a gate set ("v1" or "v2"); ValueError for anything else."""
    if isinstance(gates_version, str) and gates_version in GATES_VERSIONS:
        return gates_version
    raise ValueError(f"unknown gate set {gates_version!r}; known: {list(GATES_VERSIONS)}")


def deciding(codes, gates_version: str = "v1") -> list[str]:
    """The gates among `codes` that decide a verdict under the gate set: all of them except its report-only ones."""
    report_only = GATES_REPORT_ONLY[check_gates_version(gates_version)]
    return [code for code in codes if code not in report_only]


def _as_v2(gate_list: list[dict], mean_excess_annual) -> list[dict]:
    """A v1 gate list as gates v2 judges it. G2 passes when mean_excess_annual > 0, with no t-hurdle (its value, which
    shows the t, is v1's). A report-only gate (G8) keeps its value and need, with passed None and the note
    V2_REPORT_ONLY_NOTE. Every other gate is v1's own dict, unchanged."""
    out = []
    for g in gate_list:
        if g["gate"] == "G2":
            g = {**g, "name": V2_G2_NAME, "passed": bool(mean_excess_annual > 0), "need": V2_G2_NEED}
        elif g["gate"] in GATES_REPORT_ONLY["v2"]:
            g = {**g, "passed": None, "note": V2_REPORT_ONLY_NOTE + (f"; {g['note']}" if g["note"] else "")}
        out.append(g)
    return out


def pre_lockbox_funds(ev: dict, t_hurdle: float, gates_version: str = "v1") -> list[dict]:
    """The pre-lockbox gates G0 to G9 of a fund card under its gate set. "v1" (the default): exactly the list
    pre_lockbox returns. "v2": that list with G2 and G8 as gates v2 judges them (_as_v2); every other gate unchanged.
    ValueError for a gates_version that names no gate set."""
    version = check_gates_version(gates_version)
    out = pre_lockbox(ev, t_hurdle)
    return out if version == "v1" else _as_v2(out, ev["metrics"]["mean_excess_annual"])


# ------------------------------------------------------------------ stock cards (research/drafts/stock-gates/)
# The owner's option A (APPROVED.md, 2026-12-04). A stock card (engine: stocks) is judged by pre_lockbox_stocks: G1 and
# G5 in the stock versions below, every other gate the fund gate above, unchanged, with the same thresholds. The
# verdict is verdict_pre_lockbox and G10 the batch check, both unchanged. A stock card is never promoted on the top 200
# alone: after its lockbox it takes one replication look on ranks 201 to 400 (replication_stocks).

STOCK_LAST_PRE_LOCKBOX = "2021-12-31"   # the last NYSE session before LOCKBOX_START (2022-01-01)
STOCK_SPLITS = {2016: ("2018-12-31", "2019-01-01"),   # year of the first scoreable session ->
                2017: ("2019-12-31", "2020-01-01")}   # (end of the first half, start of the second half)
REPLICATION_BAND = (201, 400)
STOCK_GATES = ("G0", "G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9")
REPLICATION_GATES = ("R1", "R2", "R3")
_ISO_DAY = _re.compile(r"\d{4}-\d{2}-\d{2}")


def _day(x) -> str | None:
    """A date as "YYYY-MM-DD", from text, a datetime.date, a pandas.Timestamp or a numpy datetime64; None for
    anything else (None, NaT, a number, text that is not a date)."""
    try:
        if isinstance(x, _dt.datetime):                 # pandas.Timestamp is one (and NaT, which fails below)
            out = x.date().isoformat()
        elif isinstance(x, _dt.date):
            out = x.isoformat()
        elif isinstance(x, str):
            text = x.strip()
            try:
                out = _dt.date.fromisoformat(text).isoformat()
            except ValueError:
                out = _dt.datetime.fromisoformat(text).date().isoformat()
        elif type(x).__name__ == "datetime64":
            out = _dt.date.fromisoformat(str(x)[:10]).isoformat()
        else:
            return None
    except (ValueError, TypeError, AttributeError, OverflowError):
        return None
    return out if isinstance(out, str) and _ISO_DAY.fullmatch(out) else None


def _finite(x) -> float | None:
    """x as a finite float; None when it is missing, not a number, NaN or infinite."""
    if x is None or isinstance(x, (str, bytes)):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return v if math.isfinite(v) else None


def _show(v, how: str) -> str:
    """A number for a gate's text, or "n/a" when it is missing or not finite."""
    v = _finite(v)
    return "n/a" if v is None else format(v, how)


def stock_halves(first_scoreable) -> tuple[tuple[str, str], tuple[str, str]]:
    """G5's two halves of a stock card's pre-lockbox stretch, fixed by date before any run (APPROVED.md, reading 3):
    the year of the first scoreable session picks the split. ValueError for any other year (not covered by the
    owner's ruling) and for something that is not a date."""
    day = _day(first_scoreable)
    if day is None:
        raise ValueError(f"not a date: {first_scoreable!r}")
    year = int(day[:4])
    if year not in STOCK_SPLITS:
        raise ValueError(f"a first scoreable session in {year} is not covered by the owner's ruling on stock cards "
                         f"(only {sorted(STOCK_SPLITS)}: research/drafts/stock-gates/APPROVED.md)")
    first_to, second_from = STOCK_SPLITS[year]
    return (day, first_to), (second_from, STOCK_LAST_PRE_LOCKBOX)


def _placeholder_ev(**parts) -> dict:
    """A fund-shaped ev whose every input reads safely; `parts` replace whole top-level entries."""
    ev = {"leak": {"ok": True, "dates_tested": 0, "failures": []},
          "metrics": {"trades": 0, "years": 0.0, "mean_excess_annual": 0.0, "t_hac": 0.0,
                      "share_positive_years": 0.0, "top_year_share_of_pnl": 0.0},
          "twins": {"p_value": 1.0, "kind": "-"},
          "cost_stress": {"mean_excess_annual": 0.0},
          "slices": {"development": {}, "validation": {}, "post_publication": None},
          "neighbours": [],
          "alpha": {"alpha_annual": 0.0, "alpha_t": 0.0, "betas": []},
          "dsr": {"family": 0.0, "n_family": 0, "lab": 0.0, "n_lab": 0}}
    ev.update(parts)
    return ev


def _fund_inputs(code: str, ev: dict) -> dict:
    """The entries of a fund-shaped ev that fund gate `code` reads, taken from a stock ev as pre_lockbox reads them
    (a missing entry raises here, as it would there)."""
    if code == "G0":
        return {"leak": ev["leak"]}
    if code == "G2":
        m = ev["metrics"]
        return {"metrics": {**_placeholder_ev()["metrics"], "mean_excess_annual": m["mean_excess_annual"],
                            "t_hac": m["t_hac"]}}
    if code == "G3":
        return {"twins": ev["twins"]}
    if code == "G4":
        return {"cost_stress": ev["cost_stress"]}
    if code == "G6":
        slices = ev["slices"]
        post = {"post_publication": slices["post_publication"]} if "post_publication" in slices else {}
        return {"slices": {"development": {}, "validation": {}, **post}}
    if code == "G7":
        nb = ev["neighbours"]
        out = {"neighbours": nb}
        if nb:                                      # G7 compares the neighbours with the baseline's mean
            out["metrics"] = {**_placeholder_ev()["metrics"], "mean_excess_annual": ev["metrics"]["mean_excess_annual"]}
        return out
    if code == "G8":
        return {"alpha": ev["alpha"]}
    if code == "G9":
        return {"dsr": ev["dsr"]}
    raise ValueError(f"{code} is not a fund gate of the stock function")


def _stock_g1(ev) -> dict:
    """G1 (stocks), "Enough history (stocks)": at least MIN_TRADES trades over a stretch that starts at the rule's
    first scoreable session and ends at the last session before the lockbox. No years condition."""
    name = "Enough history (stocks)"
    try:
        m = ev["metrics"]
        trades = _finite(m.get("trades"))
        first, last = _day(m.get("first")), _day(m.get("last"))
        want = _day(ev.get("first_scoreable"))
    except Exception as exc:  # noqa: BLE001 - a missing input fails the gate; it never raises
        return _g("G1", name, False, "input missing or unreadable",
                  f">= {MIN_TRADES} trades from the first scoreable session to {STOCK_LAST_PRE_LOCKBOX}",
                  f"{type(exc).__name__}: {exc}"[:200])
    passed = (trades is not None and trades >= MIN_TRADES and want is not None and first == want
              and last == STOCK_LAST_PRE_LOCKBOX)
    value = f"{_show(trades, '.0f')} trades, {first or 'n/a'} to {last or 'n/a'}"
    need = f">= {MIN_TRADES} trades from {want or 'the first scoreable session'} to {STOCK_LAST_PRE_LOCKBOX}"
    note = "" if want is not None else "the first scoreable session is missing"
    return _g("G1", name, passed, value, need, note)


def _stock_g5(ev) -> dict:
    """G5 (stocks), "Stable through time (stocks)": the two halves fixed by date (stock_halves), each with a mean
    daily return after costs over cash above zero; at least MIN_POSITIVE_YEARS of the years up; the best year at most
    MAX_TOP_YEAR_SHARE of the profit (a stretch whose years sum to a loss fails)."""
    name = "Stable through time (stocks)"
    try:
        want = stock_halves(ev.get("first_scoreable"))
    except Exception:  # noqa: BLE001 - not covered by the ruling (or no date): G5 fails
        want = None
    need = (f"halves {want[0][0]} to {want[0][1]} and {want[1][0]} to {want[1][1]} (fixed by date), both > 0, "
            if want else "the halves fixed by date (a first scoreable session in 2016 or 2017), both > 0, ")
    need += f">= {MIN_POSITIVE_YEARS:.0%} of years up, top year <= {MAX_TOP_YEAR_SHARE:.0%}"
    try:
        m = ev["metrics"]
        slices = ev["slices"]
        halves = [slices.get("first_half"), slices.get("second_half")]
        halves = [h if isinstance(h, dict) else {} for h in halves]
        got = tuple((_day(h.get("from")), _day(h.get("to"))) for h in halves)
        means = [_finite(h.get("mean_excess_annual")) for h in halves]
        share = _finite(m.get("share_positive_years"))
        top = _finite(m.get("top_year_share_of_pnl"))
    except Exception as exc:  # noqa: BLE001 - a missing input fails the gate; it never raises
        return _g("G5", name, False, "input missing or unreadable", need, f"{type(exc).__name__}: {exc}"[:200])
    fixed = want is not None and got == want
    passed = (fixed and all(v is not None and v > 0 for v in means) and share is not None
              and share >= MIN_POSITIVE_YEARS and top is not None and top <= MAX_TOP_YEAR_SHARE)
    value = (f"first half {_show(means[0], '.2%')} ({got[0][0] or 'n/a'} to {got[0][1] or 'n/a'}), "
             f"second half {_show(means[1], '.2%')} ({got[1][0] or 'n/a'} to {got[1][1] or 'n/a'}), "
             f"{_show(share, '.0%')} of years up, top year {_show(top, '.0%')} of profit")
    note = "" if fixed else ("the halves are not the ones fixed by date" if want else
                             "the first scoreable session's year is not covered by the owner's ruling")
    return _g("G5", name, passed, value, need, note)


def pre_lockbox_stocks(ev: dict, t_hurdle: float, gates_version: str = "v1") -> list[dict]:
    """The pre-lockbox gates of a stock card (research/drafts/stock-gates/SPEC.md section 1): G0 to G9 in order. G1
    and G5 are the stock versions; each of the other eight is the dict pre_lockbox returns for a fund-shaped ev holding
    the same inputs (computed by pre_lockbox itself, one gate at a time). A missing or unreadable input fails its
    gate; this function never raises (a gates_version that names no gate set is refused with ValueError).

    gates_version (gates v2, 2026-12-12): the eight come from pre_lockbox_funds under the same gate set, so under
    "v2" G2 and G8 are v2's; a report-only gate (G8) whose input is missing or unreadable is shown so, with passed
    None: it never fails a verdict. Under "v1" (the default) every gate is exactly what it was before v2."""
    version = check_gates_version(gates_version)
    try:
        t_ref = float(t_hurdle)
    except (TypeError, ValueError):
        t_ref = float("nan")
    ref = {g["gate"]: g for g in pre_lockbox_funds(_placeholder_ev(), t_ref, version)}    # names, needs, notes
    out = []
    for code in STOCK_GATES:
        if code == "G1":
            out.append(_stock_g1(ev))
        elif code == "G5":
            out.append(_stock_g5(ev))
        else:
            try:
                fund = pre_lockbox_funds(_placeholder_ev(**_fund_inputs(code, ev)), t_hurdle, version)
                out.append(next(g for g in fund if g["gate"] == code))
            except Exception as exc:  # noqa: BLE001 - where the fund gate would raise, the stock gate fails
                why = f"{type(exc).__name__}: {exc}"[:200]
                if code in GATES_REPORT_ONLY[version]:          # shown as missing, never failed
                    out.append(_g(code, ref[code]["name"], None, "input missing or unreadable", ref[code]["need"],
                                  f"{ref[code]['note']}; {why}"))
                else:
                    out.append(_g(code, ref[code]["name"], False, "input missing or unreadable", ref[code]["need"],
                                  why))
    return out


def replication_stocks(ev: dict) -> list[dict]:
    """The one replication look of a stock card on ranks 201 to 400, after its lockbox (APPROVED.md, reading 6): R1
    money after costs, R2 its coin-flip twins beaten (p at most TWIN_P), R3 the card unchanged since its lockbox
    look. A missing or unreadable input fails its gate; this function never raises. Nothing runs this look yet."""
    band = f"ranks {REPLICATION_BAND[0]}-{REPLICATION_BAND[1]}"

    def part(name: str) -> dict:
        try:
            got = ev[name]
        except Exception:  # noqa: BLE001
            return {}
        return got if isinstance(got, dict) else {}

    mean = _finite(part("metrics").get("mean_excess_annual"))
    tw = part("twins")
    p = _finite(tw.get("p_value"))
    try:
        now, then = ev.get("card_sha"), ev.get("lockbox_card_sha")
    except Exception:  # noqa: BLE001
        now = then = None
    same = bool(now) and bool(then) and now == then
    return [
        _g("R1", f"Makes money after costs on {band}", mean is not None and mean > 0,
           f"{_show(mean, '.2%')}/yr after costs", "> 0"),
        _g("R2", f"Beats its coin-flip twins on {band}", p is not None and p <= TWIN_P,
           f"p = {_show(p, '.4f')} ({tw.get('kind', '?')})", f"p <= {TWIN_P}"),
        _g("R3", "The rule unchanged since its lockbox look", same,
           f"card {now or 'n/a'} now, {then or 'n/a'} at the lockbox look", "the same card, both recorded"),
    ]


def verdict_replication(gates: list[dict]) -> str:
    """PASSED_REPLICATION when R1, R2 and R3 all passed (and nothing failed), else FAILED_REPLICATION."""
    try:
        passed = {g.get("gate"): g.get("passed") for g in gates}
        ok = (all(passed.get(code) is True for code in REPLICATION_GATES)
              and not any(g.get("passed") is False for g in gates))
    except Exception:  # noqa: BLE001
        ok = False
    return "PASSED_REPLICATION" if ok else "FAILED_REPLICATION"
