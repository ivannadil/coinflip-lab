"""Red team of D09, step 3 (pre-lockbox only). PAPER research.

What a single coin-flip control can tell the owner, from step 1's twin series (rounds 1 and 2, 500 twins each):
how often the rule is ahead of one random same-volatility twin over 10, 21, 60, 126 and 252 sessions, and how far
behind it can fall (for a relative stop rule). Also the selection arithmetic for question 2.
Writes step3_results.json next to this file.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from scipy import stats as sps

HERE = Path(__file__).resolve().parent


def rolling_sum(x: np.ndarray, n: int) -> np.ndarray:
    c = np.cumsum(np.c_[np.zeros((x.shape[0], 1)), x], axis=1)
    return c[:, n:] - c[:, :-n]


def main():
    out = {"note": "PAPER research, pre-lockbox twin series (2016-04 .. 2021-12)."}
    pooled = {h: [] for h in (10, 21, 60, 126, 252)}
    for name in ("round1", "round2"):
        z = np.load(HERE / f"step1_twins_{name}.npz")
        actual, series = z["actual"], z["series"]
        diff = np.log1p(actual)[None, :] - np.log1p(series)          # log(rule) - log(twin), day by day
        r = {}
        for h in pooled:
            if diff.shape[1] <= h:
                continue
            rs = rolling_sum(diff, h)
            pooled[h].append(rs.ravel())
            r[h] = {"share_rule_ahead": float((rs > 0).mean()),
                    "p05_rule_minus_twin": float(np.expm1(np.quantile(rs, 0.05))),
                    "p01_rule_minus_twin": float(np.expm1(np.quantile(rs, 0.01)))}
        out[name] = r
    out["pooled"] = {h: {"share_rule_ahead": float((np.concatenate(v) > 0).mean()),
                         "p05_rule_minus_twin": float(np.expm1(np.quantile(np.concatenate(v), 0.05))),
                         "p01_rule_minus_twin": float(np.expm1(np.quantile(np.concatenate(v), 0.01)))}
                     for h, v in pooled.items() if v}
    # ------------------------------------------------------------------ selection arithmetic (question 2)
    p1, p2, p3 = 0.016, 0.034, 0.078          # round 1 (D05.n3), round 2 (D09), final (D09), matched twins
    p2_alpha = 0.060                          # round 2 judged on alpha against SPY instead of the mean (step 1)
    best_of_19 = 1 - (1 - p1) ** 19
    second_best_of_19 = 1 - ((1 - p1) ** 19 + 19 * p1 * (1 - p1) ** 18)
    sel = {
        "P(best of 19 no-edge runs has p <= 0.016)": best_of_19,
        "P(two of 19 no-edge runs have p <= 0.016)": second_best_of_19,
        "P(p2 <= 0.034 and p3 <= 0.078 | no edge), one pre-chosen rule": p2 * p3,
        "same, best of 4 second tries in round 2": 1 - (1 - p2 * p3) ** 4,
        "same with round 2 judged on alpha (p 0.060), best of 4": 1 - (1 - p2_alpha * p3) ** 4,
        "naive chain, all three periods": best_of_19 * p2 * p3,
        "Fisher, round 2 and final": float(sps.chi2.sf(-2 * (math.log(p2) + math.log(p3)), 4)),
        "Fisher, round 2 (alpha) and final": float(sps.chi2.sf(-2 * (math.log(p2_alpha) + math.log(p3)), 4)),
    }
    out["selection"] = sel
    # how long a shadow run needs against its control: final's own numbers
    edge = 0.1602 - 0.1125                    # rule minus the twins' mean, final (a year)
    sd_twin_mean = (0.16717 - 0.11250) / 1.645 * math.sqrt(4.88)   # one twin's noise in one year (annualised)
    sd_pair = math.sqrt(2) * sd_twin_mean     # rule against ONE control twin
    out["detection"] = {
        "edge_per_year": edge, "noise_one_twin_per_sqrt_year": sd_twin_mean, "noise_rule_vs_one_control": sd_pair,
        "P(rule ahead of control) after 10 sessions if the edge is real": float(sps.norm.cdf(edge * 10 / 252 / (sd_pair * math.sqrt(10 / 252)))),
        "after 252 sessions": float(sps.norm.cdf(edge / sd_pair)),
        "years for t = 2 against one control": (2 * sd_pair / edge) ** 2,
        "years for t = 2 against 500 twins": (2 * sd_twin_mean / edge) ** 2,
    }
    (HERE / "step3_results.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
