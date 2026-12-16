# The ledger copy: var/lab.db as of 2026-12-16 10:15 Pacific (last written 2026-12-13 10:02).
"""Group every failed card in the Coin-Flip Lab ledger by WHY it failed. Read-only: works on a backup copy of
var/lab.db (sqlite backup API), never on the live file. No strategy is run; only recorded numbers are read.

The order of the questions is fixed here, before the counts are read, and follows the order evidence is built:
  1. no signal   : not even a clear edge before costs (estimated t before costs < 2, or a loss before costs)
  2. costs       : a clear edge before costs (t >= 2 before costs) that costs removed (net <= 0 or doubled costs <= 0)
  3. twins       : made money after costs, but no better than its coin-flip twins (twin p > 0.05; at the lockbox,
                   L2: below its median twin)
  4. power       : beat its twins, but too few trades or years (G1), or t below its hurdle (G2, the league's t)
  5. market      : beat its twins and its t hurdle, but alpha over the market t < 2 (G8, v1 cards)
  6. G9          : everything else passed; the deflated Sharpe ratio for its family's trial count was below 0.95
Every card is judged on the numbers of the look where it failed, and that look is its "where": the backtest (the gates
before the lockbox, a league round), the held-back years (the lockbox, the league's final) or fresh stocks (R001's look
at ranks 201-400). A card is put in the first class whose question it fails. Estimated t before costs = t after costs
x (gross / net), since costs barely change volatility (approximate; shown with ~). At the lockbox, one unit of costs is
taken from the card's own pre-lockbox run (net minus net at double costs).
(Revised 2026-12-16 after an independent recount: the first version asked "new data" as a seventh question for the
lockbox only, which treated H005 and the league finals differently. All 67 groups otherwise matched.)
"""
import json
import math
import re
import sqlite3
import sys

SNAP = sys.argv[1]
db = sqlite3.connect(SNAP)
db.row_factory = sqlite3.Row
hyp = {r["id"]: dict(r) for r in db.execute("select * from hypotheses")}
hist = {}
for r in db.execute("select hyp_id, status, reason from status_history order by id"):
    hist.setdefault(r["hyp_id"], []).append((r["status"], r["reason"]))


def last_verdict(h, stage):
    r = db.execute("select gates from verdicts where hyp_id=? and stage=? order by id desc limit 1", (h, stage)).fetchone()
    return None if r is None else json.loads(r["gates"])


def gate(gs, code):
    for g in gs or []:
        if g["gate"] == code:
            return g
    return None


def pct(s):
    m = re.search(r"(-?\d+\.\d+)%", s or "")
    return None if m is None else float(m.group(1))


def num_after(s, key):
    m = re.search(key + r"\s*=?\s*(-?\d+\.\d+)", s or "")
    return None if m is None else float(m.group(1))


def years_of(first, last):
    from datetime import date
    a, b = date.fromisoformat(first[:10]), date.fromisoformat(last[:10])
    return (b - a).days / 365.25


rows = []
failed_ids = [h for h, r in hyp.items() if r["status"] in ("REJECTED", "FAILED_FINAL")]
for h in sorted(failed_ids, key=lambda x: hyp[x]["created_at"] + x):
    fam = hyp[h]["family"]
    reason_text = hist.get(h, [("", "")])[-1][1]
    rec = {"id": h, "family": fam, "status": hyp[h]["status"], "ledger_reason": reason_text}
    pre = last_verdict(h, "pre_lockbox")
    lock = last_verdict(h, "lockbox")
    if pre is not None:                      # an H card judged by the gates
        g2, g3, g4, g8, g9, g1 = (gate(pre, c) for c in ("G2", "G3", "G4", "G8", "G9", "G1"))
        net, t = pct(g2["value"]), num_after(g2["value"], "t")
        hurdle = num_after(g2["need"], "t >=")
        if hurdle is None:                   # gates v2: G2 has no t-hurdle; the card's own hurdle is in its header
            hurdle = float(re.search(r"t_hurdle:\s*([\d.]+)", open(hyp[h]["card_path"]).read()).group(1))
        twin_p = num_after(g3["value"], "p")
        net2x = pct(g4["value"])
        alpha_t = num_after(g8["value"], "t")
        dsr = float(re.match(r"\s*(-?\d+\.\d+)", g9["value"]).group(1))
        n_fam = int(re.search(r"with (\d+) trials", g9["value"]).group(1))
        g1_ok = g1["passed"]
        m = re.search(r"([\d.]+) years", g1["value"])
        if m:
            yrs = float(m.group(1))
        else:
            d = re.findall(r"\d{4}-\d{2}-\d{2}", g1["value"])
            yrs = years_of(d[0], d[1])
        cost = net - net2x                   # one unit of costs, % a year
        gross = net + cost
        failed = [g["gate"] for g in pre if g["passed"] is False]
        stage = "pre-lockbox gates"
        twins_fail = None
        if not failed and lock is not None:  # passed every pre-lockbox gate: the lockbox decided, on its own numbers
            l1, l2 = gate(lock, "L1"), gate(lock, "L2")
            stage = "lockbox (2022 on)"
            failed = [g["gate"] for g in lock if g["passed"] is False]
            net, t = pct(l1["value"]), num_after(l1["value"], "t")
            yrs = float(re.search(r"over ([\d.]+) years", l1["value"]).group(1))
            gross, net2x = net + cost, net - cost          # one unit of costs from the pre-lockbox run
            twin_p, twins_fail = None, l2["passed"] is False
            hurdle, alpha_t, dsr, n_fam = None, None, None, None   # the lockbox asks only L1, L2 and L3
        rec.update({"net": net, "gross": gross, "net2x": net2x, "t": t, "hurdle": hurdle, "twin_p": twin_p,
                    "twins_fail": twins_fail, "alpha_t": alpha_t, "dsr": dsr, "n_fam": n_fam, "g1_ok": g1_ok,
                    "years": yrs, "failed": failed, "stage": stage, "judged_by": "gates"})
    else:                                    # a league or bank card: its deciding trial
        st = reason_text
        if h == "R001":
            kind, label, stage, hurdle = "bank_rule", "R001", "bank bar, ranks 201-400", 3.0
        elif "final" in st:
            kind, label, stage = "league4_final", "baseline", "league final (2022 on)"
        elif "round 2" in st:
            kind, label, stage = None, "baseline", "league round 2 (2020-21)"
        else:
            kind, label, stage = None, "baseline", "league round 1 (2016-19)"
        if kind is None:
            r = db.execute("select metrics, kind from trials where hyp_id=? and kind like ? and label='baseline' "
                           "order by id desc limit 1", (h, "%r2_baseline" if "round 2" in st else "%r1_baseline")).fetchone()
        else:
            r = db.execute("select metrics, kind from trials where hyp_id=? and kind=? and label=? order by id desc "
                           "limit 1", (h, kind, label)).fetchone()
        m = json.loads(r["metrics"])
        net, cost = 100 * m["mean_excess_annual"], 100 * m["cost_annual"]
        gross, net2x = net + cost, 100 * m["mean_at_double_cost"]
        t, twin_p = m["t_hac"], m["twin_p"]
        if h != "R001":
            hm = re.search(r"t of at least (\d)", st)
            hurdle = float(hm.group(1)) if hm else 2.0
        rec.update({"net": net, "gross": gross, "net2x": net2x, "t": t, "hurdle": hurdle, "twin_p": twin_p,
                    "alpha_t": None, "dsr": None, "n_fam": None, "g1_ok": True,
                    "years": years_of(m["first"], m["last"]), "failed": [st.split(": failed ")[-1]] if ": failed " in st
                    else [st], "stage": stage, "judged_by": "league / bank"})
    # estimated t before costs (costs barely change volatility)
    net, gross, t = rec["net"], rec["gross"], rec["t"]
    t_gross = None
    if net is not None and abs(net) >= 0.02 and t is not None:
        t_gross = t * gross / net
    rec["t_gross"] = t_gross
    # where it failed
    if rec["stage"].startswith("lockbox") or rec["stage"].startswith("league final"):
        rec["where"] = "held-back years"
    elif rec["id"] == "R001":
        rec["where"] = "fresh stocks"
    else:
        rec["where"] = "backtest"
    # the fixed order
    twin_p = rec["twin_p"]
    if gross <= 0 or (t_gross is not None and t_gross < 2.0 and (net <= 0 or rec["net2x"] <= 0)):
        cls = "no signal"
    elif net <= 0 or rec["net2x"] <= 0:
        cls = "costs"
    elif (twin_p is not None and twin_p > 0.05) or rec.get("twins_fail"):
        cls = "twins"
    elif (rec["g1_ok"] is False) or (t is not None and rec["hurdle"] is not None and t < rec["hurdle"]):
        cls = "power"
    elif rec["alpha_t"] is not None and rec["alpha_t"] < 2.0 and "G8" in rec["failed"]:
        cls = "market"
    elif "G9" in rec["failed"]:
        cls = "G9"
    else:
        cls = "other"
    rec["class"] = cls
    # years of this data the measured effect would need to reach its t hurdle, taken at face value
    rec["years_needed"] = (rec["years"] * (rec["hurdle"] / t) ** 2) if (t and t > 0 and net > 0 and rec["hurdle"]) \
        else None
    near = []
    if twin_p is not None and 0.05 < twin_p <= 0.10:
        near.append(f"twins p {twin_p:.3f}")
    if rec["dsr"] is not None and 0.94 <= rec["dsr"] < 0.95:
        near.append(f"DSR {rec['dsr']:.3f}")
    if t is not None and rec["hurdle"] and 0.9 * rec["hurdle"] <= t < rec["hurdle"]:
        near.append(f"t {t:.2f} vs {rec['hurdle']:.1f}")
    rec["near_miss"] = "; ".join(near)
    rows.append(rec)

import os
json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(SNAP)), "failures.json"), "w"), indent=1, default=str)

order = ["no signal", "costs", "twins", "power", "market", "G9", "other"]
print(f"{len(rows)} failed cards (REJECTED {sum(r['status']=='REJECTED' for r in rows)}, "
      f"FAILED_FINAL {sum(r['status']=='FAILED_FINAL' for r in rows)})\n")
for c in order:
    rs = [r for r in rows if r["class"] == c]
    if not rs:
        continue
    print(f"== {c}: {len(rs)}")
    for r in rs:
        tg = "" if r["t_gross"] is None else f"~{r['t_gross']:.1f}"
        yn = "" if r["years_needed"] is None else f"{r['years_needed']:.0f}y"
        hs = "-" if r["hurdle"] is None else f"{r['hurdle']:.0f}"
        print(f"  {r['id']:5} {r['family'][:22]:22} {r['stage'][:24]:24} net {r['net']:+6.2f} gross {r['gross']:+6.2f} "
              f"(t {tg:>5}) 2x {r['net2x']:+6.2f} t {r['t']:+5.2f}/{hs} twin p "
              f"{'' if r['twin_p'] is None else format(r['twin_p'], '.3f'):>5} alpha t "
              f"{'' if r['alpha_t'] is None else format(r['alpha_t'], '+.2f'):>5} DSR "
              f"{'' if r['dsr'] is None else format(r['dsr'], '.3f'):>5} n_fam {r['n_fam'] or '':>3} "
              f"yrs {r['years']:4.1f} need {yn:>6} {('NEAR: ' + r['near_miss']) if r['near_miss'] else ''}")
    print()

print("Where they failed:")
for w in ("backtest", "held-back years", "fresh stocks"):
    rs = [r for r in rows if r["where"] == w]
    print(f"  {w}: {len(rs)}" + ("" if w == "backtest" else "  " + ", ".join(f"{r['id']} ({r['class']})" for r in rs)))
