"""Synthetic-only: is the stock-swap twin test (G3) calibrated for an EVENT-TIMED rule (H037's class) when the events
carry zero-mean jumps (no premium)? Made-up markets; no ledger, no report path, no real data.

Market: real sessions 2016-01-04..2021-12-31, K keys, market factor + idiosyncratic noise; each key reports once a
quarter at a fixed calendar offset (seasonal, like real earnings) with a few days of jitter; on the report session the
night return gets an extra N(0, jump) move, mean zero. known["sec_202"] = 1 on that session. The rule is
qlab.stocks.earnings_rules.PredictedEarningsWindow with H037's parameters; G3 is league4.run_scored's twin p-value.
"""
import sys, time, json
sys.path.insert(0, "/Users/ishanv/coinflip-lab-sg")
import numpy as np
import pandas as pd
from qlab import cal, config
assert str(config.ROOT) == "/Users/ishanv/coinflip-lab-sg"
from qlab.research import league4, gates, stock_runner
from qlab.stocks.costs import StockCostModel
from qlab.stocks.earnings_rules import PredictedEarningsWindow
from qlab.stocks.panel import FundRef, StockPanel
from tests.synth_stocks import _bars, _prices, B

H037 = dict(bar_minutes=30, predict_days=364, lead_sessions=5, late_cap_sessions=5, cluster_gap=20,
            quiet_sessions=40, cycle_min=50, cycle_max=75, places=40)
DAYS = cal.sessions("2016-01-04", "2021-12-31")
NB = np.array([7 if cal.is_early_close(x) else 13 for x in DAYS], dtype=np.int64)


def market(seed, K=80, jump=0.05, drift=0.0004, idio_day=0.012, idio_night=0.006, season_width=30, jitter=4):
    rng = np.random.default_rng(seed)
    D = len(DAYS)
    keys = [f"S{k:03d}" for k in rng.permutation(K)]
    mn, md = rng.normal(drift / 2, 0.004, D), rng.normal(drift / 2, 0.007, D)
    beta = rng.uniform(0.6, 1.4, K)
    night = beta[None, :] * mn[:, None] + rng.normal(0, idio_night, (D, K))
    day = beta[None, :] * md[:, None] + rng.normal(0, idio_day, (D, K)) * rng.uniform(0.7, 1.5, K)[None, :]
    flags = np.zeros((D, K))
    # each key: a fixed offset (days after quarter end) inside the season, jittered each quarter
    offset = rng.integers(12, 12 + season_width, K)
    qends = pd.date_range("2015-12-31", "2021-12-31", freq="QE")
    sess = DAYS.asi8
    for k in range(K):
        for qe in qends:
            when = qe + pd.Timedelta(days=int(offset[k] + rng.integers(-jitter, jitter + 1)))
            pos = int(np.searchsorted(sess, when.value, side="left"))
            if 0 < pos < D:
                flags[pos, k] = 1.0
                night[pos, k] += rng.normal(0.0, jump)        # zero-mean report-night jump: NO premium
    O, C = _prices(night, day)
    o, h, l, c = _bars(O, C, NB)
    v = np.where(np.isfinite(c), 1000.0, 0.0)
    U = np.ones((D, K))
    rank = np.tile(np.arange(1, K + 1, dtype=float), (D, 1))
    fO, fC = _prices(mn[:, None], md[:, None])
    fo, fh, fl, fc = _bars(fO, fC, NB)
    with np.errstate(all="ignore"):
        f_night = np.r_[np.nan, fO[1:, 0] / fC[:-1, 0] - 1.0]
    ref = {"SPY": FundRef(fo[:, :, 0], fh[:, :, 0], fl[:, :, 0], fc[:, :, 0],
                          np.where(np.isfinite(fc[:, :, 0]), 1000.0, 0.0), np.full((D, B), np.nan),
                          fO[:, 0], fC[:, 0], f_night, fC[:, 0] / fO[:, 0] - 1.0)}
    p = StockPanel(DAYS, keys, o, h, l, c, v, O, C, NB, bar_minutes=30, U=U, rank=rank, ref=ref,
                   aux={"rf": np.full(D, 0.01)})
    p.known["sec_202"] = flags
    p.meta = {"conventions": "synthetic"}
    return p


def one(seed, n_twins=100, **kw):
    panel = market(seed, **kw)
    rule = PredictedEarningsWindow(**H037)
    e = league4.run_scored(rule, "stock_swap", panel, "2017-01-03", StockCostModel(), n_twins=n_twins, seed=3,
                           check_leak=False, twin_vol_history=True)
    ev = stock_runner.core_evidence(e, "2017-01-03")
    ev["leak"] = {"ok": None, "dates_tested": 0, "failures": []}
    ev["slices"]["post_publication"] = None
    ev["neighbours"] = []
    ev["dsr"] = {"family": float("nan"), "n_family": 0, "lab": float("nan"), "n_lab": 0}
    g = {x["gate"]: x["passed"] for x in gates.pre_lockbox_stocks(ev, 2.0)}
    m = e["metrics"]
    return {"seed": seed, "p": e["twins"]["p_value"], "p_unmatched": e["twins"]["unmatched"]["p_value"],
            "trades": m["trades"], "mean": m["mean_excess_annual"], "t": m["t_hac"], "alpha_t": m["alpha_t"],
            "twin_mean": e["twins"]["twin_mean_annual"], "G": g}


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 50
    jump = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
    tag = sys.argv[3] if len(sys.argv) > 3 else "j"
    out = []
    t0 = time.time()
    for s in range(n):
        out.append(one(1000 + s, jump=jump))
        if s % 10 == 9:
            print(s + 1, "markets", round(time.time() - t0), "s", flush=True)
    json.dump(out, open(f"/private/tmp/claude-501/s/526504440620/scratchpad/review/event_null_{tag}.json", "w"))
    p = np.array([r["p"] for r in out]); pu = np.array([r["p_unmatched"] for r in out])
    print("jump", jump, "markets", n, "mean trades", np.mean([r["trades"] for r in out]))
    for lim in (0.05, 0.10):
        print(f"G3 matched p<={lim}: {np.mean(p <= lim):.3f}   unmatched: {np.mean(pu <= lim):.3f}")
    print("G3 matched p>=0.95:", np.mean(p >= 0.95))
    from scipy import stats as ss
    print("KS matched:", ss.kstest(p, "uniform"))
    for gname in ("G2", "G3", "G8"):
        print(gname, np.mean([r["G"][gname] for r in out]))
