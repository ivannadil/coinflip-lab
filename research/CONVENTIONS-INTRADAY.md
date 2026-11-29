# Measurement conventions for intraday tests (version 1.5, 2026-11-29)

The daily conventions are in `CONVENTIONS.md`. This page defines how a rule that trades inside the day is
simulated and measured. An auditor should be able to reproduce any intraday number from a hypothesis card,
the cached minute files and this page, without reading the engine. Everything is paper trading.

Version 1 covers rules that are **flat overnight**: every position is closed by the end of the regular
session. Long-only, no leverage, as everywhere in this lab.

Versions 1.1 to 1.3 (the same night as 1.0, before any real test) close holes in the look-ahead test that
the independent tests found, add four panel fields that drafted rules needed, make costs depend on the time
of day, and settle the sentences two independent readers found loose. The lists of changes are at the end.

## 1. Data

- One-minute bars per symbol in `data/cache/minute/<SYMBOL>/<YYYY>.csv.gz` (Alpaca market-data API, the
  all-exchange feed, **raw prices**: not adjusted for splits or dividends). Columns `t,o,h,l,c,v,n,vw`.
  `t` is the start of the minute in UTC; `vw` is the bar's volume-weighted average price.
- The regular session is 09:30 to 16:00 New York time. Its minutes are numbered m = 0 (the bar that starts at
  09:30) to m = 389 (the bar that starts at 15:59). On an early-close day (close at 13:00) the session has
  210 minutes, m = 0 to 209. For real data `n_minutes[d]` is 390 or 210, from the lab's NYSE calendar. The
  engine itself accepts any session length from 1 to 390 (tests use short ones).
- Bars stamped at or after the session's close (the 16:00 bar with the closing print, and after-hours bars on
  early-close days) are not part of the minute grid.
- A minute with no trade has no bar. On the grid its `o, h, l, c, vw` are missing (NaN) and its `v` is 0.
  Nothing is filled in the observed fields.

## 2. The minute panel

`qlab.intraday.panel.MinutePanel` holds, for D sessions, 390 minute slots and N symbols:

| Field | Shape | Meaning |
|---|---|---|
| `days` | D | the sessions (pandas DatetimeIndex, no time zone, increasing) |
| `symbols` | N | list of tickers |
| `n_minutes` | D | the session's length in minutes (integers, 1 to 390) |
| `o, h, l, c, vw` | D x 390 x N | observed raw prices, NaN where no trade or beyond the session's last minute |
| `v` | D x 390 x N | shares traded, 0 where no trade or beyond the last minute |
| `overnight` | D x N | the total-return night return of day d (previous close to this open) from the daily store; NaN if unknown |
| `day_return` | D x N | the total-return close-to-close return of day d from the daily store; NaN if unknown |
| `split_factor` | D x N | the product of every split ratio that took effect on or before day d (1.0 before the first split). It only counts splits so far, so it says nothing about the future. A raw volume of day a is put on day b's share basis by multiplying it by `split_factor[b] / split_factor[a]`; a raw price by multiplying it by `split_factor[a] / split_factor[b]` |
| `aux` | dict of pandas Series indexed by `days` | daily series; `aux[name][d]` is day d's own closing value |
| `known` | dict of pandas Series indexed by `days` | calendar facts published in advance; `known[name][d]` is about day d and may be used on day d |

Constructor: `MinutePanel(days, symbols, o, h, l, c, v, n_minutes, vw=None, overnight=None, day_return=None,
split_factor=None, aux=None, known=None)`. Arrays are float64 (`n_minutes` int). Defaults: `vw` all-NaN,
`overnight` and `day_return` all-NaN, `split_factor` all ones, `aux` and `known` empty.

Helpers (methods):
- `px()` returns D x 390 x N: the last traded price so far today (the close `c` carried forward within the
  day; NaN before the day's first trade and beyond the last minute).
- `fill_open()` returns D x 390 x N, the price a market order sent at the start of minute m is assumed to
  get before costs: `o[d, m]` if that minute has a trade; otherwise the last traded price before m today
  (`px` at m-1); and if there has been no trade yet today, the open of the first later minute that has one
  (the order waits). NaN beyond the last minute, and NaN for a whole day in which the symbol never trades.
- `last_price()` returns D x N: the last traded price of the session (`px` at the session's last minute).
- `first_trade_minute()` returns D x N integers: the first minute of the day with a trade, or -1 if none.
- `copy()`, and `truncate_days(k)` (the first k sessions), and `slice_days(a, b)` (sessions a to b-1).
- `for_rules()` returns a read-only view of the same data on which `fill_open()`, `last_price()` and
  `first_trade_minute()` raise `RuntimeError`. The look-ahead test, the twin test's custom twins and every
  runner hand a rule this view, never the full panel.

**`fill_open()`, `last_price()` and `first_trade_minute()` belong to the engine. A rule cannot read them**:
before a symbol's first trade of the day `fill_open()` holds a price from the future, `last_price()` is the
end of the day, and `first_trade_minute()` says when the open will come. A rule reads `o, h, l, c, vw, v`
and `px()`.

`split_factor` starts at 1.0 on the panel's first session and multiplies in each split that takes effect on
a later session of the panel, so its level depends on where the panel starts. Only ratios between two days
are meaningful, and those do not depend on the start.

Cross-day comparisons must not mix raw prices or volumes from different days (a split or a dividend would
look like a move). Yesterday's close on today's price scale is
`o[d, first traded minute] / (1 + overnight[d])`. Volumes of different days are compared on one share basis
with `split_factor`, as in the table above.

That level is exact only to about one part in a hundred million (the daily file's prices carry float
rounding, and the first minute's open need not equal the official open). A rule that compares a price with a
level built from another day's prices, such as "the gap is filled" or "the gap is given back", must therefore
say how a tie is treated and allow for it: count prices within one part in ten million of the level as equal
to it (`P <= C0 * (1 + 1e-7)` for "at or below", `P >= C0 * (1 - 1e-7)` for "at or above"). Rules drafted before
version 1.4 (league 1) compare exactly; their audit found two cent-exact ties in 164 trades that broke the other
way (`research/audits/league1-L08-cleanroom.md`).

`qlab.intraday.panel.build_minute_panel(symbols, start=None, end=None)` builds the panel from the cache:
bars on the calendar's grid, `overnight` and `day_return` with the daily panel's total-return definition
(Yahoo's dividend adjustment: on an ex-dividend day the previous close is the close minus the dividend),
computed from the daily file's open, close and dividend directly (`exact_daily_returns`, since 1.4), `split_factor` from the daily file's `split` column, `aux["VIX"]`, and `known` with
`early_close`, `fomc` (scheduled announcement days), `cpi` and `empsit` (scheduled release days) as 0/1, and, for
each symbol, `ex_dividend_or_split_<SYMBOL>` (since 1.5).
Only facts whose dates are published in advance belong in `known`: the look-ahead test trusts it.

## 3. What a rule may know (the information rule)

A rule returns target weights `W` with shape D x 390 x N. `W[d, m, i]` is the fraction of the bot's capital
held in symbol i **during** minute m of day d. The trade that changes the holding from `W[d, m-1]` to
`W[d, m]` is made at the start of minute m.

- `W[d, m]` may use the observed bars of day d for minutes 0 to m-1 only; every bar of earlier days;
  `day_return` and `aux` up to day d-1; `split_factor` up to and including day d (a split's date is
  announced in advance, and the factor counts only splits so far); `known` for any day (it is public in
  advance); and `overnight[d, i]` only from the minute after symbol i's first trade of day d (so never for
  m = 0; for a symbol whose first trade is at minute k, from m = k+1; never on a day it does not trade).
- Weights are finite, between 0 and 1, and sum to at most 1 across symbols in every minute. Weights at
  minutes at or beyond `n_minutes[d]` must be 0.

The look-ahead test is `qlab.intraday.leak.check(strategy, panel, n_points=12, deep_days=3, idle_days=2,
max_change_points=3000, seed=5)`. A test point is a (day, minute) pair. For a point (d, m) it corrupts, in a
copy of the panel: every observed field (`o, h, l, c, vw, v`) of day d from minute m onward and of every
later day; `overnight`, `day_return`, `split_factor` and `aux` of every later day; `day_return` and `aux` of
day d itself; and `overnight[d, i]` for every symbol whose first trade of day d is at minute m or later, or
that does not trade that day. It does this three times: once multiplying by random factors; once blanking to
NaN (volume to 0, `split_factor` to 1); and once "thinning", which blanks a random half of the corrupted
minutes (each minute of day d from m onward and of later days is blanked with probability one half, for all
symbols together) and multiplies the rest by random factors, so that which later minutes have a bar changes
too. `known`, and `split_factor` of day d and earlier, are not corrupted. The
rule's weights for all earlier days and for day d up to and including minute m must be unchanged. The rule
is always given the `for_rules()` view.

Points tested:
1. `n_points` random points over the whole panel, plus the panel's very last minute.
2. **Every minute of `deep_days` whole days**, drawn at random from the days on which the rule holds
   something (if it never trades, from all days), **and of `idle_days` whole days** drawn from the days on
   which it holds nothing (if there are any). The idle days are there for a rule that stays out of a day
   because of what happens later in it: such a rule has no weight change to try on that day.
3. **Every point at which the rule's own weight changes**, on every day: each minute m where `W[d, m]`
   differs from `W[d, m-1]` (with `W[d, -1] = 0`). If there are more than `max_change_points` of them, that
   many are drawn at random and the result says so. A rule that looks ahead at one decision, or only on a
   few special days, is caught here because every one of its decisions is tried. (Random points and three
   whole days miss such rules: found by the independent tests on 2026-11-29.)

To keep points 2 and 3 fast, a point on day d is first tried on a short panel: day d, the 80 sessions before
it and the one after it (`slice_days`). That is valid only if the rule behaves the same there, so the test
first compares the rule's weights for day d on the short panel with its weights on the full panel. If they
differ (the rule needs more history), a panel of 400 sessions before d is tried next under the same check,
and if that differs too, the panel from the first session to the day after d.

It returns `{"ok": bool, "failures": [...], "points_tested": int, "change_points_total": int,
"change_points_tested": int}`.

## 4. Fills and returns

- Fill price before costs for a trade at the start of minute m: `F[d, m, i] = fill_open()[d, m, i]`, the
  first price of the minute in which the new holding starts.
- At the end of the session every position is sold at the last traded price, `L[d, i] = last_price()[d, i]`.
  Nothing is held overnight.
- Return of symbol i over minute m (last = `n_minutes[d] - 1`):
  `r[d, m, i] = F[d, m+1, i] / F[d, m, i] - 1` for m < last, and `r[d, last, i] = L[d, i] / F[d, last, i] - 1`.
- A symbol that does not trade at all on day d has no prices. Any weight in it on that day is treated as 0
  everywhere (returns, costs, exposure, turnover, trades), and each such (day, minute, symbol) cell with a
  non-zero weight adds one to `zeroed_weights`.
- Gross return of the portfolio in minute m: `g[d, m] = sum over i of W[d, m, i] x r[d, m, i]`.
- A weight is treated as constant while the target does not change. The small drift of a holding's true
  weight as prices move inside a day is ignored.
- A fill in a minute with no trade uses the last traded price with no penalty. That is fair for funds that
  trade every minute and optimistic for thinly traded ones; a card that trades a thin fund must say so.

## 5. Costs

- Traded value at the start of minute m: `dW[d, m, i] = |W[d, m, i] - W[d, m-1, i]|`, with `W[d, -1] = 0`.
  The closing sale adds `W[d, last, i]`, charged in the last minute.
- Cost per side for symbol i in minute m of day d, as a fraction of traded value:
  `side[d, m, i] = max(floor, half_spread[d, m, i]) + extra`.
  - `extra` = 0.35 basis points: an average 0.10 for the SEC fee on sales plus 0.25 for slippage.
  - `floor` = 0.15 basis points. The floor applies to every half-spread, measured or assumed.
  - `half_spread[d, m, i]` comes from the measured table when the model has one for the symbol:
    `table[symbol][year]` holds two numbers in basis points, `open` and `rest`. Minutes 0 to 14 use `open`,
    later minutes use `rest`. A year missing from the table uses the nearest year that is present (the
    earlier one when two are equally near). Year keys may be integers or strings.
  - Without a table entry for the symbol: half of a one-cent spread, `0.5 x tick / P[d, i]`, where
    `P[d, i]` is the open of the day's first bar that has a trade and `tick` = 0.01 dollars.
- `qlab.intraday.costs.IntradayCostModel(tick=0.01, extra_bps=0.35, floor_bps=0.15, multiplier=1.0,
  half_spread_table=None, open_minutes=15)`. `scaled(k)` returns a copy with every cost multiplied by k.
  `side_cost(panel)` returns the D x 390 x N array (zeros beyond a session's last minute, and zeros for a
  symbol on a day it does not trade, where no weight can be held anyway).
  `IntradayCostModel.measured()` loads the table from `data/reference/half_spread_bps.json`
  (written by `qlab minute spreads`; see `qlab/data/quotes.py`).
- Cost in minute m: `cost[d, m] = sum over i of dW[d, m, i] x side[d, m, i]`; the closing sale is charged at
  the last minute's rate.
- Every result is also reported with costs doubled.

## 6. Daily results

- Net return of minute m: `g[d, m] - cost[d, m]`.
- Net return of day d: the product over its minutes of `(1 + net)` minus 1. This is also the day's **excess
  return over cash**: a bot that is flat overnight earns the same T-bill interest on all its money whatever
  it does during the day, and no interest accrues inside a session.
- Means, Sharpe ratios and t-statistics are computed on the daily net returns over every session in the test
  period, including days with no trade, exactly as in `CONVENTIONS.md` (annual mean = daily mean x 252;
  Newey-West t-statistic with `floor(4 x (n/100)^(2/9))` lags).

`qlab.intraday.engine.run_intraday(W, panel, costs=None)` returns an `IntradayResult` with:
`days`, `symbols`, `daily_excess` (pandas Series: the day's net return), `daily_gross_excess` (the product
over minutes of `(1 + g)` minus 1, no costs), `daily_cost` (Series: the sum of the day's minute costs),
`exposure` (Series: the mean of total weight over the day's own `n_minutes[d]` minutes), `turnover`
(Series: the day's traded value including the closing sale), `trades` (DataFrame, below) and
`zeroed_weights` (int). It raises `ValueError` for a weight that is not a finite number, for a weight below
-1e-12, for weights summing above 1 + 1e-9, for a wrong shape, and for a non-zero weight at or beyond
`n_minutes[d]`. Weights between -1e-12 and 0 are treated as 0. It never changes the array it is given.

## 7. Trades

A trade is a run of consecutive minutes within one day with a non-zero weight in one symbol. `trades` has
one row per trade: `day`, `symbol`, `entry_minute`, `exit_minute` (the last minute held), `minutes`,
`weight` (mean weight over the run), `gross` (the symbol's compounded return over the run), and `ret` =
`gross` minus one entry and one exit at the rates of the entry minute and of the exit
(`side[d, entry_minute, i]` plus the rate at which the holding was sold: `side[d, exit_minute + 1, i]`, or the
last minute's rate when it was held to the close). A holding whose weight changes without reaching zero is
one trade; its `ret` is per unit of weight and leaves out the resizing costs, which are in the daily series.
So the trade table does not add up to the daily returns: gates use the daily series; win rates and averages
per trade use the table.

## 8. Summary numbers

`qlab.intraday.metrics.summarize(result)` returns a dict with at least: `sessions`, `years` (sessions/252,
rounded to 2 places as in the daily summary), `first`, `last`, `mean_excess_annual`,
`gross_mean_excess_annual`, `cost_annual` (mean daily cost x 252), `vol_annual`, `sharpe`, `t_hac`,
`max_drawdown`, `longest_underwater_sessions`, `by_year` (compounded net return per calendar year, rounded to
5 places as in the daily summary), `share_positive_years` (among years with a non-zero result),
`n_years_active`, `top_year_share_of_pnl`, `exposure` (mean of the daily exposure), `turnover_annual`,
`trades`, `trades_per_day` (trades / sessions), `win_rate` (share of trades with `ret` > 0), `avg_win`,
`avg_loss`, `expectancy_per_trade`, `median_trade`, `avg_minutes_held`. Definitions match
`qlab.backtest.metrics.summarize` wherever the name is the same.

## 9. Coin-flip twins

`qlab.intraday.twins` provides two generic twins, each returning a weight array of the same shape:
- `day_shuffle(W, panel, rng)`: within each calendar year, the weight patterns of sessions of the same length
  are dealt out to those same sessions in a random order (one random permutation per year and per session
  length). Exposure by time of day, the number of trades and the weights are the same; which day each pattern
  lands on is random. It asks whether the rule's choice of days and its reaction to that day's prices add
  anything.
- `time_shift(W, panel, rng)`: each day's pattern is rotated by a random number of minutes, drawn evenly
  from 0 to `n_minutes[d] - 1` (a different draw each day), within that day's own session length, so the same
  holdings fall at other times of the same day. A holding that the rotation wraps around the end of the day
  is split in two; that is accepted, and it means a rule that is invested all day should use `day_shuffle`.

`twin_test(W, panel, costs, kind, n=500, seed=3, null_weights=None)` runs n twins and returns
`{"kind", "applicable", "actual_annual", "twin_mean_annual", "twin_p95_annual", "p_value", "percentile",
"n_twins"}`: `actual_annual` is the rule's mean daily net return x 252; `twin_mean_annual` and
`twin_p95_annual` are the mean and the 95th percentile of the same number across twins; `percentile` is the
share of twins strictly below the rule, times 100; `p_value = (1 + number of twins whose mean net daily
return is at least the rule's) / (1 + n)`. `kind` is `"day_shuffle"`, `"time_shift"` or `"custom"` (then
`null_weights(panel, rng)` supplies each twin); any other kind raises `ValueError`. `applicable` is False,
and the p-value and percentile NaN, when the rule never trades, or when the first 20 twins (all of them if
n is below 20) equal the rule's own weights (a rule with the same pattern every day cannot be tested by
shuffling days).

## 10. The strategy contract

A rule is an object with `name`, `params`, a `symbols` list and `weights(panel) -> numpy array D x 390 x N`
in the order of `panel.symbols` restricted to its own symbols (the engine is given a panel built for exactly
`strategy.symbols`). It may define `null_weights(panel, rng)` for a custom twin. The base class is
`qlab.intraday.base.IntradayStrategy(**params)`, which rejects unknown parameters like the daily base class.

## 11. Limits of version 1

- No overnight holdings, no shorting, no leverage, no limit orders and no stop orders: every trade is a
  market order filled at the first price of the minute after the decision, plus a cost. A "stop" in a rule
  means "the bar closed beyond the level, so sell at the next minute's first price".
- The first trade a rule can make on information from today is at minute 1 (09:31). A rule that decides
  from earlier days alone may hold from minute 0; it is then filled at the first trade of the 09:30 bar. The
  closing auction print is never traded: a holding kept to the end is sold at the last regular trade.
- An earlier day's last traded price is `px()` at that day's last minute (`n_minutes - 1`); a rule may read
  it, like every bar of earlier days.
- A minute bar does not show the quote. The fill model can be wrong by about the spread; that is why spreads
  are measured from quotes and why costs are also doubled in every report.
- Arrays are dense. A panel of about 30 symbols over 11 years fits in memory; "every stock" needs a
  different layout and comes later.

## Changes from version 1.0 to 1.1 (2026-11-29, before any real test)

1. Look-ahead test: every minute of a few whole days is now tried, not only random points (section 3).
2. `overnight[d, i]` may be used only after symbol i's first trade of the day, and the test enforces it.
3. Rules may not read `fill_open()` or `last_price()` (section 2).
4. New panel fields: `vw`, `day_return`, `split_factor`, `known`; new helpers `first_trade_minute()` and
   `slice_days()`.
5. Costs depend on the minute: a measured half-spread table with an `open` and a `rest` value per symbol and
   year; `side_cost` is D x 390 x N; the floor applies to measured values too (section 5).
6. Weights: not-a-number raises; tiny negatives down to -1e-12 are treated as zero (section 6).
7. `day_shuffle` permutes among sessions of equal length; `time_shift` draws 0 to n-1 evenly; `twin_test`
   defines every field, refuses an unknown kind, and is not applicable when twins equal the rule (section 9).
8. Defined: `daily_gross_excess`, `daily_cost`, `exposure` over the day's own minutes, `zeroed_weights`,
   `P[d, i]`, rounding of `years` and `by_year`, and what a trade's `ret` leaves out (sections 4 to 8).

## Changes from version 1.1 to 1.2 (2026-11-29, before any real test)

1. `split_factor` now counts the splits so far (on or before day d), so it carries no information about the
   future; it may be used on day d; the test corrupts it for later days only (sections 2 and 3).
2. Look-ahead test: every point at which the rule's weight changes is tried, on every day, up to
   `max_change_points`; a short panel is used only when the rule gives the same weights on it; the result
   reports how many change points exist and how many were tried (section 3).
3. Rules receive `panel.for_rules()`, on which `fill_open()` and `last_price()` raise (section 2).
4. `overnight[d, i]` is never usable on a day symbol i does not trade (section 3).
5. Cost table: the earlier year wins a tie, string year keys are accepted, and a symbol on a day it does not
   trade costs zero (section 5). Twin test: "the first 20 twins" means all of them when n is below 20.

## Changes from version 1.2 to 1.3 (2026-11-29, before any real test)

1. `first_trade_minute()` also raises on the rules view; `split_factor`'s level is relative to the panel's
   first session (section 2).
2. Look-ahead test: a third corruption that removes a random half of the later bars; whole-day sweeps also
   on days the rule sits out (`idle_days`); a 400-session panel is tried before the full history
   (section 3).

## Changes from version 1.3 to 1.4 (2026-11-29, after league 1 had run)

1. `overnight` and `day_return` are computed from the daily file's open, close and dividend directly, with the
   same definition as before, instead of from ratios of rounded adjusted closes. The two agree to about one
   part in a million on all 21 funds from 2016; the change only matters for ties (section 2).
2. Rules that compare a price with a level built from another day's prices allow for ties (section 2). League 1
   ran under version 1.3 and is not re-run: the audit shows the difference (0.03 points a year on L08 in round
   1, two trades in 164) and that no verdict depends on it.

## Changes from version 1.4 to 1.5 (2026-11-29, before any slate-2 run)

1. `known` gains one series per symbol, `known["ex_dividend_or_split_<SYMBOL>"]`, built from the daily file:
   1 on a session on which the fund goes ex-dividend (`dividend` above zero) or a split takes effect (`split` a
   positive ratio other than 1), 0 on any other session the daily file has a row for, and NaN where the file has
   no row for the session or the symbol has no daily file. Ex-dividend and split dates are declared before they
   happen, so the flag is public in advance and may be used on its own day (section 3, `known`). A rule that
   stands aside on those days must treat NaN as "not known" and stand aside too. Every existing field and
   behaviour is unchanged; the flag exists so that a rule comparing yesterday's raw prices with today's (slate-2
   draft S09) can skip the mornings when the two are on different scales (section 2).
