# H044 design check on SYNTHETIC prices only (no lab returns): the chosen design is five equity funds, 20 seasons.
# Effect sizes are assumptions from the literature (Andrade et al. 2013: about 10 points a year, IR 0.34).
import sys, math, json, sqlite3
import numpy as np
from scipy import stats as sps
sys.path.insert(0, '.')
from qlab.backtest import stats
con = sqlite3.connect('file:var/lab.db?mode=ro', uri=True)
fam = [json.loads(m or '{}').get('sr_daily') for (m,) in con.execute(
    "SELECT metrics FROM trials WHERE family='calendar_behavioural' AND kind!='lockbox'")]
fam = [f for f in fam if f is not None]; N_FAM = len(fam) + 5
T_REAL = 5120
var_null = 1 / (T_REAL - 1); var_obs = float(np.var(fam, ddof=1)) if len(fam) > 1 else 0
emax = stats.expected_max_sharpe(N_FAM, max(var_null, var_obs))
bar = (emax + sps.norm.ppf(0.95) / math.sqrt(T_REAL - 1)) * math.sqrt(252)
print(f"G9 bar for 5,120 sessions, calendar_behavioural ({len(fam)} earlier + 5 = {N_FAM} trials): Sharpe {bar:.2f} a year")
Y, H = 252, 126
def one(rng, gap, prem=0.06, vol=0.18, n=5, seasons=20, rho=0.85):
    T = seasons * Y
    sd = vol / math.sqrt(Y); win = (np.arange(T) % Y) < H
    mu = np.where(win, (prem + gap / 2) / Y, (prem - gap / 2) / Y)
    c = rng.standard_normal(T)
    R = mu[:, None] + sd * (math.sqrt(rho) * c[:, None] + math.sqrt(1 - rho) * rng.standard_normal((T, n)))
    w = np.repeat(win[:, None].astype(float) / n, n, axis=1)
    W = np.repeat(w, 2, 0); X = np.repeat(R / 2, 2, 0)
    tw = stats.shift_twins(W, X, np.zeros(2 * T), n=1000, seed=int(rng.integers(1 << 30)))
    x = (w * R).sum(1)
    return tw['p_value'] <= 0.05, stats.dsr(x, N_FAM, fam) >= 0.95, x.mean() * Y, x.std() * math.sqrt(Y)
for gap in (0.0, 0.05, 0.10, 0.15, 0.20, 0.30):
    rng = np.random.default_rng(29)
    o = [one(rng, gap) for _ in range(300)]
    g3 = np.mean([a for a, b, c, d in o]); g9 = np.mean([b for a, b, c, d in o]); both = np.mean([a and b for a, b, c, d in o])
    m = np.mean([c for a, b, c, d in o]); s = np.mean([d for a, b, c, d in o])
    print(f"gap {gap*100:4.0f} pts/yr: held-half excess {m*100:5.1f}%/yr, vol {s*100:4.1f}%, Sharpe {m/s:4.2f} | "
          f"G3 {g3:5.1%}  G9 {g9:5.1%}  both {both:5.1%}")
