# G9 hurdle: the smallest annual Sharpe whose DSR reaches 0.95, for a given window length and family,
# using the lab's own dsr() and the ledger's recorded trial Sharpes (read-only). No strategy returns are computed.
import math, sqlite3, json, sys
import numpy as np
from scipy import stats as sps
sys.path.insert(0, '.')
from qlab.backtest import stats
con = sqlite3.connect('file:var/lab.db?mode=ro', uri=True)
def fam_sharpes(f):
    out = []
    for (m,) in con.execute("SELECT metrics FROM trials WHERE family=? AND kind!='lockbox'", (f,)):
        try:
            v = json.loads(m or '{}').get('sr_daily')
        except Exception:
            v = None
        if v is not None: out.append(v)
    return out
def hurdle(T, n_family, fam):
    var_null = 1.0/(T-1.0)
    var_obs = float(np.var(fam, ddof=1)) if fam and len(fam) > 1 else 0.0
    emax = stats.expected_max_sharpe(n_family, max(var_null, var_obs))
    sr_d = emax + sps.norm.ppf(0.95)/math.sqrt(T-1.0)   # normal returns (skew 0, kurtosis 3)
    return sr_d*math.sqrt(252), emax*math.sqrt(252), var_obs > var_null
windows = {'stocks 2017-01..2021-12': 1259, 'funds 2002-07..2021-12 (bond funds)': 4890,
           'funds 1999-01..2021-12 (sectors)': 5790, 'funds 1993-02..2021-12 (SPY)': 7270}
fams = ['NEW (no earlier trials)', 'trend_following', 'forecast_combination', 'event_risk_premium',
        'calendar_behavioural', 'dividend_demand', 'liquidity_provision', 'carry', 'bond_index_flows']
print(f"{'family':24s} n_before  " + '  '.join(f'{w[:22]:>22s}' for w in windows))
for f in fams:
    fs = [] if f.startswith('NEW') else fam_sharpes(f)
    n_before = 0 if f.startswith('NEW') else con.execute("SELECT COUNT(*) FROM trials WHERE family=? AND kind!='lockbox'", (f,)).fetchone()[0]
    cells = []
    for w, T in windows.items():
        # the card's own 5 trials (baseline + 4 neighbours) are in the family when G9 is read
        h, em, used_obs = hurdle(T, n_before + 5, fs)
        cells.append(f"{h:5.2f} (luck {em:4.2f}){'*' if used_obs else ' '}")
    print(f"{f:24s} {n_before:7d}  " + '  '.join(f'{c:>22s}' for c in cells))
print("* = the family's own spread of trial Sharpes is wider than chance alone, so it sets the bar")
