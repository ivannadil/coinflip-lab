# Measurement conventions for intraday tests (version 1, 2026-11-28)

The daily conventions are in `CONVENTIONS.md`. This page defines how a rule that trades inside the day is
simulated and measured. An auditor should be able to reproduce any intraday number from a hypothesis card,
the cached minute files and this page, without reading the engine. Everything is paper trading.

Version 1 covers rules that are **flat overnight**: every position is closed by the end of the regular
session. Long-only, no leverage, as everywhere in this lab.

## 1. Data

- One-minute bars per symbol in `data/cache/minute/<SYMBOL>/<YYYY>.csv.gz` (Alpaca market-data API, the
  all-exchange feed, **raw prices**: not adjusted for splits or dividends). Columns `t,o,h,l,c,v,n,vw`.
  `t` is the start of the minute in UTC.
- The regular session is 09:30 to 16:00 New York time. Its minutes are numbered m = 0 (the bar that starts at
  09:30) to m = 389 (the bar that starts at 15:59). On an early-close day (close at 13:00) the session has
  210 minutes, m = 0 to 209. `n_minutes[d]` is 390 or 210. The calendar is the lab's NYSE calendar.
- Bars stamped at or after the session's close (the 16:00 bar with the closing print, and after-hours bars on
  early-close days) are not part of the minute grid.
- A minute with no trade has no bar. On the grid its `o, h, l, c` are missing (NaN) and its `v` is 0. Nothing
  is filled in the observed fields.

## 2. The minute panel

`qlab.intraday.panel.MinutePanel` holds, for D sessions, 390 minute slots and N symbols:

| Field | Shape | Meaning |
|---|---|---|
| `days` | D | the sessions (pandas DatetimeIndex, no time zone, increasing) |
| `symbols` | N | list of tickers |
| `n_minutes` | D | 390, or 210 on an early close (integers) |
| `o, h, l, c` | D x 390 x N | observed raw prices, NaN where no trade or beyond the session's last minute |
| `v` | D x 390 x N | shares traded, 0 where no trade or beyond the last minute |
| `overnight` | D x N | the total-return night return of day d (previous close to this open) from the daily store; NaN if unknown |
| `aux` | dict of pandas Series indexed by `days` | daily series; `aux[name][d]` is day d's own closing value |

Constructor: `MinutePanel(days, symbols, o, h, l, c, v, n_minutes, overnight=None, aux=None)`. Arrays are
float64 (`n_minutes` int). Missing `overnight` becomes all-NaN; missing `aux` becomes `{}`.

Helpers (methods):
- `px()` returns D x 390 x N: the last traded price so far today (the close `c` carried forward within the
  day; NaN before the day's first trade and beyond the last minute).
- `fill_open()` returns D x 390 x N, the price a market order sent at the start of minute m is assumed to
  get before costs: `o[d, m]` if that minute has a trade; otherwise the last traded price before m today
  (`px` at m-1); and if there has been no trade yet today, the open of the first later minute that has one
  (the order waits). NaN beyond the last minute, and NaN for a whole day in which the symbol never trades.
- `last_price()` returns D x N: the last traded price of the session (`px` at the session's last minute).
- `copy()`, and `truncate_days(k)` (the first k sessions).

Cross-day comparisons must not mix raw prices from different days (a split or a dividend would look like a
price move). Yesterday's close on today's price scale is `o[d, first traded minute] / (1 + overnight[d])`.

`qlab.intraday.panel.build_minute_panel(symbols, start=None, end=None)` builds the panel from the cache.

## 3. What a rule may know (the information rule)

A rule returns target weights `W` with shape D x 390 x N. `W[d, m, i]` is the fraction of the bot's capital
held in symbol i **during** minute m of day d. The trade that changes the holding from `W[d, m-1]` to
`W[d, m]` is made at the start of minute m.

- `W[d, m]` may use the observed bars of day d for minutes 0 to m-1 only, every bar of earlier days,
  `overnight` up to and including day d (the open of day d is public at 09:30, but see the next line), and
  `aux` up to day d-1.
- `W[d, 0]`, the holding during the first minute, may use nothing from day d at all: not its bars and not
  `overnight[d]` (the opening price is not known before the opening trade). From m = 1 on, `overnight[d]`
  may be used.
- Weights are between 0 and 1 and sum to at most 1 across symbols in every minute. Weights at minutes at or
  beyond `n_minutes[d]` must be 0.

The look-ahead test (`qlab.intraday.leak.check(strategy, panel, n_points=12, seed=5)`) picks random (day,
minute) points. For each point (d, m) it corrupts, in a copy of the panel: every observed field of day d from
minute m onward, every field of every later day, `overnight` of later days (and of day d itself when m = 0),
and `aux` from day d onward. It does this twice: once multiplying by random factors, once blanking to NaN
(volume to 0). The rule's weights for all earlier days and for day d up to and including minute m must be
unchanged. It returns `{"ok": bool, "failures": [...], "points_tested": int}`.

## 4. Fills and returns

- Fill price before costs for a trade at the start of minute m: `F[d, m, i] = fill_open()[d, m, i]`.
- At the end of the session every position is sold at the last traded price, `L[d, i] = last_price()[d, i]`.
  Nothing is held overnight.
- Return of symbol i over minute m (last = `n_minutes[d] - 1`):
  `r[d, m, i] = F[d, m+1, i] / F[d, m, i] - 1` for m < last, and `r[d, last, i] = L[d, i] / F[d, last, i] - 1`.
  Where either price is missing the return is 0 and any weight there is treated as 0 (counted in
  `zeroed_weights`).
- Gross return of the portfolio in minute m: `g[d, m] = sum over i of W[d, m, i] x r[d, m, i]`.
- A weight is treated as constant while the target does not change. The small drift of a holding's true
  weight as prices move inside a day is ignored.

## 5. Costs

- Traded value at the start of minute m: `dW[d, m, i] = |W[d, m, i] - W[d, m-1, i]|`, with `W[d, -1] = 0`.
  The closing sale adds `W[d, last, i]`, charged in the last minute.
- Cost per side for symbol i on day d, as a fraction of traded value:
  `side[d, i] = max(floor, 0.5 x tick / P[d, i]) + extra`, where `P[d, i]` is the day's first traded price,
  `tick` = 0.01 dollars (a one-cent quoted spread, so half a cent is paid each way), `extra` = 0.35 basis
  points (an average 0.10 for the SEC fee on sales plus 0.25 for slippage), and `floor` = 0.15 basis points.
  Defaults live in `qlab.intraday.costs.IntradayCostModel(tick=0.01, extra_bps=0.35, floor_bps=0.15,
  multiplier=1.0, per_symbol_half_spread_bps=None)`. `per_symbol_half_spread_bps` (a dict) replaces the
  one-cent term for the symbols it names. `scaled(k)` returns a copy with every cost multiplied by k.
  `side_cost(panel)` returns the D x N array.
- Cost in minute m: `cost[d, m] = sum over i of dW[d, m, i] x side[d, i]`, plus the closing sale's cost in the
  last minute.
- The one-cent spread is an assumption for very liquid funds. It must be checked against measured spreads
  before any result is trusted, and every result is also reported with costs doubled.

## 6. Daily results

- Net return of minute m: `g[d, m] - cost[d, m]`.
- Net return of day d: the product over its minutes of `(1 + net)` minus 1. This is also the day's **excess
  return over cash**: a bot that is flat overnight earns the same T-bill interest on all its money whatever
  it does during the day, and no interest accrues inside a session.
- Means, Sharpe ratios and t-statistics are computed on the daily net returns over every session in the test
  period, including days with no trade, exactly as in `CONVENTIONS.md` (annual mean = daily mean x 252;
  Newey-West t-statistic with `floor(4 x (n/100)^(2/9))` lags).

`qlab.intraday.engine.run_intraday(W, panel, costs=None)` returns an `IntradayResult` with:
`days`, `symbols`, `daily_excess` (pandas Series, net), `daily_gross_excess`, `daily_cost` (Series, the day's
total cost as a fraction of capital), `exposure` (Series: the mean over the day's minutes of total weight),
`turnover` (Series: the day's traded value including the closing sale, as a fraction of capital),
`trades` (DataFrame, below) and `zeroed_weights` (int). It raises `ValueError` for a negative weight, for
weights summing above 1 (tolerance 1e-9), for a wrong shape, and for a non-zero weight at or beyond
`n_minutes[d]`.

## 7. Trades

A trade is a run of consecutive minutes within one day with a non-zero weight in one symbol. `trades` has
one row per trade: `day`, `symbol`, `entry_minute`, `exit_minute` (the last minute held), `minutes`,
`weight` (mean weight over the run), `gross` (the symbol's compounded return over the run), and `ret` =
`gross` minus the cost of one entry and one exit (`2 x side[d, i]`). A holding whose weight changes without
reaching zero is one trade.

## 8. Summary numbers

`qlab.intraday.metrics.summarize(result)` returns a dict with at least: `sessions`, `years` (sessions/252),
`first`, `last`, `mean_excess_annual`, `gross_mean_excess_annual`, `cost_annual` (mean daily cost x 252),
`vol_annual`, `sharpe`, `t_hac`, `max_drawdown`, `longest_underwater_sessions`, `by_year` (compounded net
return per calendar year), `share_positive_years` (among years with a non-zero result), `n_years_active`,
`top_year_share_of_pnl`, `exposure` (mean of the daily exposure), `turnover_annual`, `trades`,
`trades_per_day` (trades / sessions), `win_rate`, `avg_win`, `avg_loss`, `expectancy_per_trade`,
`median_trade`, `avg_minutes_held`. Definitions match `qlab.backtest.metrics.summarize` wherever the name is
the same.

## 9. Coin-flip twins

`qlab.intraday.twins` provides two generic twins, each returning a weight array of the same shape:
- `day_shuffle(W, panel, rng)`: within each calendar year, the weight patterns of the full-length sessions
  are dealt out to those same sessions in a random order (one random permutation per year). Early-close
  sessions keep their own pattern. Exposure by time of day, the number of trades and the weights are the
  same; which day each pattern lands on is random. It asks whether the rule's choice of days and its reaction
  to that day's prices add anything.
- `time_shift(W, panel, rng)`: each day's pattern is rotated by a random number of minutes within that day's
  own session length (a different shift each day), so the same holdings fall at other times of the same day.
  A holding that the rotation wraps around the end of the day is split in two; that is accepted.

`twin_test(W, panel, costs, kind, n=500, seed=3, null_weights=None)` runs n twins and returns
`{"kind", "applicable", "actual_annual", "twin_mean_annual", "twin_p95_annual", "p_value", "percentile",
"n_twins"}` with `p_value = (1 + number of twins whose mean net daily return is at least the rule's) /
(1 + n)`. `kind` is `"day_shuffle"`, `"time_shift"` or `"custom"` (then `null_weights(panel, rng)` supplies
each twin). `applicable` is False, and the p-value NaN, when the rule never trades.

## 10. The strategy contract

A rule is an object with `name`, `params`, a `symbols` list and `weights(panel) -> numpy array D x 390 x N`
in the order of `panel.symbols` restricted to its own symbols (the engine is given a panel built for exactly
`strategy.symbols`). It may define `null_weights(panel, rng)` for a custom twin. The base class is
`qlab.intraday.base.IntradayStrategy(**params)`, which rejects unknown parameters like the daily base class.

## 11. Limits of version 1

- No overnight holdings, no shorting, no leverage, no limit orders: every trade is a market order filled at
  the next minute's first price plus a cost.
- A minute bar does not show the quote. The fill model can be wrong by about the spread; that is why costs
  are also doubled in every report and why spreads must be measured.
- Arrays are dense. A panel of about 30 symbols over 11 years fits in memory; "every stock" needs a
  different layout and comes later.
