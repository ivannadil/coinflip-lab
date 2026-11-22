"""The gates. Thresholds live here and nowhere else.

Changing a threshold changes the meaning of every past verdict. Do not edit one to
let a strategy through; a change needs the owner's say-so, a note in
RESEARCH_LOG.md, and a re-run of the noise test (qlab noise-test).
"""
from __future__ import annotations

import math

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
