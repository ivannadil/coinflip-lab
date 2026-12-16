"""G9's bar today, per family: the smallest annual Sharpe whose deflated Sharpe ratio reaches 0.95 for a NEW card
(baseline + 4 neighbours = 5 more trials), with the lab's own stats code and the ledger's recorded trial Sharpes.
Same method as research/drafts/stack-3/power/g9_hurdle.py. Normal returns assumed (skew 0, kurtosis 3).

Read-only. Run it on a backup copy of the ledger, never on var/lab.db itself:
    .venv/bin/python -c "import sqlite3; s=sqlite3.connect('file:var/lab.db?mode=ro', uri=True); d=sqlite3.connect('/tmp/lab-copy.db'); s.backup(d)"
    .venv/bin/python research/drafts/loop-v2/g9_bars.py /tmp/lab-copy.db
"""
import json
import math
import sqlite3
import sys

import numpy as np
from scipy import stats as sps

sys.path.insert(0, ".")
from qlab.backtest import stats  # noqa: E402

con = sqlite3.connect(sys.argv[1])
fams = [r[0] for r in con.execute("select distinct family from trials where kind!='lockbox' order by family")]


def fam_sr(f):
    out = []
    for (m,) in con.execute("select metrics from trials where family=? and kind!='lockbox'", (f,)):
        v = json.loads(m or "{}").get("sr_daily")
        if v is not None:
            out.append(v)
    return out


def bar(T, n, srs):
    var_null = 1 / (T - 1)
    var_obs = float(np.var(srs, ddof=1)) if len(srs) > 1 else 0.0
    emax = stats.expected_max_sharpe(n, max(var_null, var_obs))
    return (emax + sps.norm.ppf(0.95) / math.sqrt(T - 1)) * math.sqrt(252), var_obs > var_null


W = {"stocks 5y": 1259, "funds 20y": 5040, "funds 29y": 7270}
print(f"{'family':24} {'trials':>6} {'cards':>5} | " + " | ".join(f"{k:>10}" for k in W) + " | set by the spread?")
for f in fams + ["(a new family)"]:
    if f == "(a new family)":
        n0, srs, cards = 0, [], 0
    else:
        n0 = con.execute("select count(*) from trials where family=? and kind!='lockbox'", (f,)).fetchone()[0]
        srs = fam_sr(f)
        cards = con.execute("select count(*) from hypotheses where family=?", (f,)).fetchone()[0]
    cells, flag = [], False
    for T in W.values():
        b, used = bar(T, n0 + 5, srs)
        flag = flag or used
        cells.append(f"{b:10.2f}")
    print(f"{f:24} {n0:6d} {cards:5d} | " + " | ".join(cells) + f" | {'yes' if flag else 'no'}")
print("\nThe bar from the count alone (spread at chance level):")
for n in (5, 10, 20, 30, 50, 100):
    print(f"  {n:3d} trials: funds 20y {bar(5040, n, [])[0]:.2f}, funds 29y {bar(7270, n, [])[0]:.2f}, "
          f"stocks 5y {bar(1259, n, [])[0]:.2f}")
