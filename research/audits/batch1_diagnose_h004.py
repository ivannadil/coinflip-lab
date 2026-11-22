"""Diagnose the H004 mismatch: which five sessions are held (pre-lockbox only)."""
import sys; sys.path.insert(0, "/Users/ishanv/coinflip-lab/research/audits")
import json
import pandas as pd
import batch1_cleanroom as B

start = max(B.load("SPY").index.min(), B.load("IEF").index.min())
idx = B.sessions(start)
_, fe = B.month_pos(idx)
_, _, stock_w = B.h004_weights(idx)

def variant(hold_mask_fn):
    wn, wd = B.zeros(idx, ["SPY", "IEF"]), B.zeros(idx, ["SPY", "IEF"])
    sig = stock_w.shift(1)            # signal read at the close of t-1, position held over session t
    held = hold_mask_fn()
    wn["IEF"] = (held & (sig > 0.6)).astype(float); wn["SPY"] = (held & (sig < 0.6)).astype(float)
    wd[:] = wn.values
    return B.summarize(B.run("v", wn, wd, ["SPY", "IEF"], idx))

out = {
    "A_my_reading_decide_at_last5_closes_hold_next_session": B.summarize(B.h004()),
    "B_lab_reading_hold_last5_sessions_decide_at_prior_close": variant(lambda: fe <= 5),
}
for k, v in out.items():
    print(k, json.dumps({x: v[x] for x in ["mean_excess_annual", "gross_mean_excess_annual", "vol_annual", "sharpe", "t_hac", "trades", "exposure"]}))
json.dump(out, open("/Users/ishanv/coinflip-lab/research/audits/batch1_h004_diagnosis.json", "w"), indent=2)
