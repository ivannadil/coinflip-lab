"""Synthetic-only check: are the stock-swap twin p-values of RandomStockWindows uniform under no edge?
Made-up markets (tests/synth_stocks.full_span_panel); no ledger, no report path."""
import sys, time, json
sys.path.insert(0, "/Users/ishanv/coinflip-lab-sg")
import numpy as np
from qlab import config
assert str(config.ROOT) == "/Users/ishanv/coinflip-lab-sg"
from qlab.research import stock_noise
from qlab.stocks.costs import StockCostModel
from tests.synth_stocks import full_span_panel

n_rules = int(sys.argv[1]) if len(sys.argv) > 1 else 100
panels = [int(x) for x in (sys.argv[2].split(",") if len(sys.argv) > 2 else ["7", "8", "9"])]
nkeys = int(sys.argv[3]) if len(sys.argv) > 3 else 60
out = []
costs = StockCostModel()
plan = stock_noise.settings(n_rules)
for ps in panels:
    panel = full_span_panel(n_keys=nkeys, seed=ps, months_out=0.1, drift=0.0004)
    t0 = time.time()
    for s in plan:
        row = stock_noise.score_rule(s, panel, costs, n_twins=100)
        out.append({"panel": ps, "i": s["i"], "twin_p": row["twin_p"], "gates": row["gates"],
                    "dropped": row.get("twin_dropped_trades"), "trades": row["trades"],
                    "t": row["t_hac"], "alpha_t": row["alpha_t"]})
    print("panel", ps, "done", round(time.time() - t0), "s", flush=True)
json.dump(out, open(f"/private/tmp/claude-501/s/526504440620/scratchpad/review/calib_{nkeys}.json", "w"))
p = np.array([r["twin_p"] for r in out if r["twin_p"] is not None])
print("rules", len(out), "with p", len(p))
for lim in (0.01, 0.05, 0.10, 0.25, 0.5):
    print(f"share p <= {lim}: {np.mean(p <= lim):.3f}")
from scipy import stats as ss
print("KS vs uniform:", ss.kstest(p, "uniform"))
for g in ("G1", "G2", "G3", "G4", "G5", "G8"):
    print(g, np.mean([r["gates"][g] for r in out]))
print("all six", np.mean([all(r["gates"].values()) for r in out]))
print("dropped trades total", sum(r["dropped"] or 0 for r in out))
