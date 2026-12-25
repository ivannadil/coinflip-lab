# Measurement conventions

Every result in this lab is computed this way. An auditor should be able to reproduce any number from the
hypothesis card, the cached data files and this page, without reading the engine.

## Data
- Daily bars per symbol in `data/cache/daily/<SYMBOL>.csv.gz` (Yahoo via yfinance): `open, high, low, close`
  are split-adjusted but not dividend-adjusted; `adj_close` is adjusted for both; `dividend` is the cash amount
  on the ex-date.
- Total-return prices: for each day, factor = `adj_close / close`; adjusted open = `open x factor`; adjusted
  close = `adj_close`.
- The calendar is the NYSE session calendar (`exchange_calendars`, code `XNYS`). Series are aligned to it.
- Risk-free rate: `_IRX.csv.gz` (`^IRX`, 13-week T-bill yield in percent, annual). Forward-fill missing days,
  divide by 100, floor at zero.
- VIX: `VIX.csv.gz`, column `close` (Cboe). The file ends on 2026-12-24: the nightly download was stopped on 2026-12-25
  on the owner's yes (unclear licence, no bot uses it). From then on the panel's VIX is unknown (NaN).
- FOMC dates: `data/reference/fomc_dates.csv`; use rows with `scheduled == 1` only.

## Segments
Each session t has two segments:
- night[t]: adjusted open[t] / adjusted close[t-1] - 1
- day[t]:   adjusted close[t] / adjusted open[t] - 1

A strategy sets a weight per symbol for each segment. Weights are between 0 and 1 and sum to at most 1.
Positions change only at the open (start of a day segment) or the close (start of a night segment).

## Cash and excess returns
- Cash earns the T-bill rate. The accrual for night[t] is `rf[t-1] x (calendar days from t-1 to t) / 360`,
  using the rate of the previous session. Day segments accrue nothing.
- A segment's excess return is `sum over symbols of weight x (segment return - cash accrual) - cost`.
- A session's excess return is `(1 + night excess) x (1 + day excess) - 1`.
- All means, Sharpe ratios and t-statistics are on daily excess returns over every session in the test
  period, including the days with no position. Annual figures multiply the daily mean by 252 and the daily
  standard deviation by sqrt(252).

## Costs
- 1.5 basis points of traded value per side (0.5 spread + 1.0 slippage), charged on the absolute change in
  each symbol's weight between consecutive segments, at the segment where the new weight starts.
- The first position of a test pays an entry cost; no exit cost is charged for a position still open at the end.
- 2026-12-12 (card H042, rule R8): USO, DBA, UUP, FXY, TIP and BWX cost 10 basis points per side, half of an 18 bp
  quoted spread plus 1 bp of slippage, because no spread history from 2007 on was found for them. The engine's
  default `CostModel` carries them in `per_symbol_bps` (`engine.ADDED_FUND_BPS`), so every card that trades them pays
  it. Every other symbol stays at 1.5 bp. Doubled costs (G4) double these too: 20 bp.

## Test period
- A test starts at the first date on which every symbol the strategy trades has data.
- Pre-lockbox tests end at 2021-12-31. Data after that date is the lockbox and may be read once per
  hypothesis, by the pipeline only.

## Exposure
"Average position" in reports is the mean total weight over all segments, counting each night and each day
as one segment. A strategy that holds every night and never during the day shows 50%. It is not the share of
clock time or of sessions with a position. The first session's night, which has no return, still counts as a
segment (with weight zero).

## The first session
The first session of a test has no night return (there is no previous close in the test window). If a
strategy's rules put it in the market on that session, the position is entered at that session's open and
pays the entry cost there.

## Trades
A trade is a run of consecutive segments with a non-zero weight in one symbol. Its return is the compounded
excess return of the symbol over the run minus one entry and one exit cost. Two details, clarified 2026-11-29
after the batch-2 audit (the numbers were always computed this way):
- The trade list charges an exit cost even on a trade still open at the end of the test, so that every trade
  is measured the same way. The daily return series does not (see Costs). Win rates and averages per trade
  come from the trade list; every gate uses the daily series.
- Where a rule resizes a holding without closing it, the trade's return is per unit of weight and leaves out
  the resizing costs. Those costs are in the daily series.

## t-statistic
Mean of daily excess returns divided by its Newey-West standard error with
`floor(4 x (n/100)^(2/9))` lags and Bartlett weights.
