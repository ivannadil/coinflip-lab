# Slate 4: the interface the builder and the blind tester both follow

The cards (research/hypotheses/H038 to H041) are the rules. This page fixes only names, signatures and the few
mechanical choices a card leaves to the code. Where this page and a card disagree, the card wins and the
disagreement is reported. PAPER research only. Nothing here is imported by the live side's decisions.

## Strategy classes (qlab/strategies/slate4.py; registered in qlab.strategies.incubator.REGISTRY on import)

Every class follows qlab/strategies/base.py: `incubator.make(name, params)`, `.symbols`, `.weights(panel)` returning
`(night, day)` DataFrames indexed by `panel.sessions` with one column per symbol, weights >= 0 summing to at most 1.
Unknown params raise ValueError. "Strict timing" means: the target decided after the close of session t is the day
weight of session t+1 and the night weight of session t+2 (CONVENTIONS, segments); nothing is held before the first
decision.

| name | card | params (defaults = the card's baseline) | symbols | notes |
|---|---|---|---|---|
| `profit_loss_exits` | H038 | symbol "SPY", take_profit 0.10, stop_loss 0.05, pause_sessions 21 | [symbol] | also `.targets(panel)`: the 1/0 decision after each close |
| `treasury_carry_slope` | H039 | fund "IEF", spread "T10Y3M", threshold 0.0 | [fund, spread] | the spread column is data only: its weight is always 0 |
| `trend_guarded_put_write` | H040 | series "PUTMODEL_ATM", signal "SPY", months 10 | [series, signal] | the signal column is data only: its weight is always 0 |
| `fixed_risk_stack` | H041 | components: list of {label, strategy, params, vol} | union of the components' symbols, in component order | `.shares`: {label: share}, shares = (1/vol) normalised to sum 1 |

Mechanical choices:
- H039 reads the spread from `panel.fields["c"][spread]`, filled forward, and uses the value of the session before
  the decision session (the card's publication lag). Decision sessions are the last session of each month
  (`cal.month_positions(sessions)["from_end"] == 1`).
- H040's roll sessions are the standard monthly expiry sessions: the third Friday of each month, or the last session
  before it when that Friday is not a session. The decision for the cycle that starts at roll session r uses data
  up to the close of the session before r only: SPY's adjusted close (`panel.fields["c"][signal]`) on that session
  against the mean of SPY's adjusted closes on the last `months` month-end sessions up to and including that session
  (on if strictly above; off if fewer than `months` month-ends exist or a value is missing). The target is that
  decision for every session from r to the session before the next roll; before the first roll it is 0; strict timing
  then turns targets into weights.
- `fixed_risk_stack` adds share x each component's night and day weights, fund by fund.

## The put-writing model (qlab/research/putmodel.py), the card H040's A1-A9

Constants, each named as in the card: `VIX_TO_ATM = 1.15` (A1); `SKEW = {0.0: 1.0, 0.05: 1.18, 0.10: 1.39}` (A2,
multiples of ATM volatility by moneyness); `DIV_YIELD = 0.018` (A3); `HALF_SPREAD = {0.0: 0.036, 0.05: 0.0695,
0.10: 0.143}` (A4, fractions of the option's model price).

Functions:
- `bs_put(S, K, T, r, q, sigma) -> float`: the Black-Scholes price of a European put; T in years; r and q
  continuously compounded; at T <= 0 it returns max(K - S, 0).
- `expiry_sessions(sessions) -> pd.DatetimeIndex`: the standard monthly expiry sessions among `sessions` (third
  Friday, or the last session before it when that Friday is not a session).
- `build_series(spy_close, vix_close, irx, kind) -> pd.Series`: the daily value of the $1 account, indexed by the
  NYSE sessions from the first expiry session on or after SPY's first session to the last session of the inputs.
  `spy_close` is SPY's raw close (`close` column of the cache, split-adjusted, not dividend-adjusted); `vix_close`
  the VIX close; `irx` the ^IRX close in percent. All three are reindexed to the sessions; VIX and SPY are filled
  forward (A8); the rate is ^IRX / 100, filled forward, floored at 0. `kind` is "ATM" (sell at moneyness 0), "OTM5"
  (sell at 0.05) or "SPREAD10" (sell at 0 and buy at 0.10).
- `write_series(kinds=("ATM", "OTM5", "SPREAD10"))`: builds each from the lab's cache and stores it with
  `qlab.data.store._write` as `PUTMODEL_<kind>`, columns open, high, low, close, adj_close, volume, dividend, split:
  close = adj_close = the value; open = the previous session's value (the first row: its own value); high and low =
  the larger and smaller of open and close; volume, dividend and split 0. Source string names the module and the
  constants.

The account, step by step (A3-A8):
- Volatility on session t for an option at moneyness m: `VIX_t / 100 / VIX_TO_ATM * SKEW[m]`.
- Time to expiry: calendar days from session t to the expiry session / 365.
- Rate: `r_t = max(IRX_t, 0) / 100` in the formula; cash accrues `cash *= 1 + r_{t-1} * days / 360` from t-1 to t
  (the engine's convention for cash).
- First session (the first expiry session): the account holds 1 in cash. The value recorded for that session is 1.
  At its close it sells n = 1 / K puts (K = S x (1 - m_sold)) at `bs_put(...) * (1 - HALF_SPREAD[m_sold])` each, and
  for SPREAD10 buys n wings (K2 = S x (1 - 0.10)) at `bs_put(...) * (1 + HALF_SPREAD[0.10])`, both expiring at the
  next expiry session.
- Each later session t: accrue cash from t-1; if t is an expiry session, settle the expiring options at intrinsic on
  S_t (cash -= n x max(K - S_t, 0); for the spread cash += n x max(K2 - S_t, 0)), then sell new ones as above with
  n = cash / K; record the value = cash - n x bs_put(mid, sold) (+ n x bs_put(mid, wing) for the spread), at S_t and
  VIX_t with the time to the open options' expiry.
- n is fractional. No early exercise. No option is bought back before expiry.

## Tests

- The builder's own tests: tests/test_slate4_build.py.
- The blind tester's tests: tests/test_slate4_spec.py, written from the cards, CONVENTIONS and this page only (never
  from qlab/strategies/slate4.py, qlab/research/putmodel.py or the builder's tests), on synthetic data only.
- Neither runs a strategy on real prices, nor prints or summarises any return, mean, Sharpe ratio, drawdown or chart
  of a strategy or of a PUTMODEL series. Checks on real data are structural only: rows, dates, missing values,
  positive values, the look-ahead test's pass or fail, trade counts.
