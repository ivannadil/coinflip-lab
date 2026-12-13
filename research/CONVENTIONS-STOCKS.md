# Measurement conventions for stock tests (version 1.7, 2026-11-30; league 4's rounds and final are 1.6)

The daily conventions are in `CONVENTIONS.md` and the intraday ones in `CONVENTIONS-INTRADAY.md`. This page defines
how a rule that picks among many stocks is simulated and measured. An auditor should be able to reproduce any number
from a draft, the cached files and this page, without reading the engine. Everything is paper trading. Long-only, no
leverage, no shorting, as everywhere in this lab. Written before any league-4 rule exists or any stock price was read
for a rule.

What is new compared with the intraday engine: hundreds of stocks (not 21 funds), a universe that changes every
month, positions that may be held overnight and for days, dividends, splits and spin-offs on individual stocks,
stocks that stop trading, and a coin-flip twin that swaps the stock instead of the day.

## 1. Data

- **Keys.** A stock is identified by a key from `qlab.data.stocks.spells()`: the ticker for a membership spell still
  running at the member list's last row, `<TICKER>_<YYYYMMDD>` for one that ended (the date is its last day). The
  same company may appear under two keys (FB_20220608 and META); they are treated as different stocks.
- **15-minute bars**: `qlab.data.stocks.load_bars15(key)`: Alpaca's own 15-minute bars (raw prices; columns o, h, l,
  c, v, n, vw; bars that start from 09:30 up to, not including, 16:00; index = start of the bar, New York time). They
  equal the one-minute bars added up (checked on AAPL, 2026-11-29: open, high, low, close and shares identical) and
  are the panel's source: a 30-minute bar is two 15-minute bars (first open, highest high, lowest low, last close,
  summed shares and trades, share-weighted average price). Not every key has every year: only the years in
  `minute_plan()`.
- **Minute bars**: `qlab.data.stocks.load_minute(key)` (same columns, one-minute). Still downloading on 2026-11-29;
  not used by version 1.
- **Daily bars**: `qlab.data.stocks.load_daily(key)`: raw o, h, l, c, v, n, vw, and `c_split`, `c_div` (the close
  adjusted for splits only and for dividends only); `data/cache/stocks/daily_all/<KEY>.csv.gz` holds `c_all` (adjusted
  for splits, dividends and spin-offs). The daily bar's open and close are the official open and close.
- **Universe**: `data/reference/sp500/top200.csv`. `U[d, k] = 1` when key k is in the top 200 of day d's month AND
  its spell covers day d (`start <= d < end`). The month's list is fixed at its first session from earlier data, so
  U is known in advance and may be used on any day.
- **Funds** (references, not tradable in league 4): the 21 funds' minute bars (`qlab.data.minute.load`) and daily
  files (`qlab.data.store.load`), on the same grid.
- **T-bill and VIX**: as in `CONVENTIONS.md`.

### 1a. Corporate actions, derived from the daily file

All three come from ratios of adjusted to raw closes. Adjusted closes are rounded to the cent, so ratios carry noise
of about `0.01 / price`; the derivation must not turn that noise into events.

- Split factor `fs[d] = c_split[d] / c[d]`, dividend factor `fv[d] = c_div[d] / c[d]`, total factor
  `fa[d] = c_all[d] / c[d]`.
- **Split** on day e when `fs[e] / fs[e-1]` differs from 1 by more than 1%. The ratio `s[e]` (new shares per old
  share) is `fs[e] / fs[e-1]` snapped to the nearest ratio p/q with p, q in 1..50 (4, 20, 3/2, 1/10 for a reverse
  split). `s = 1` on every other day.
- **Dividend** on day e when `fv[e] / fv[e-1] - 1` exceeds `max(2e-4, 3 x 0.01 / c_div[e-1])`. Amount, in cash per
  share held at the close of e-1: `D[e] = c[e-1] x (1 - fv[e-1] / fv[e])`, rounded to 4 decimals. (Checked by hand
  on 2026-11-29: Alpaca's dividend adjustment is multiplicative; AAPL 2016-02-04 gives 0.5247 against the paid 0.52,
  and 2020-08-07 gives 0.823 against 0.82.)
- **Spin-off value** on day e when `fa` jumps by more than the split and dividend together explain: with
  `x[e] = (fa[e] / fa[e-1]) / ((fs[e] / fs[e-1]) x (fv[e] / fv[e-1]))`, an event when `x[e] - 1` exceeds 0.5%. Value
  per share held at the close of e-1: `SV[e] = c[e-1] x (1 - 1 / x[e])`.
- `qlab.stocks.actions.corporate_actions(key)` returns one row per event day: `date, split, dividend, spin_value`.
  Tests: AAPL 4:1 on 2020-08-31, TSLA 5:1 on 2020-08-31, NVDA 10:1 on 2024-06-10, AMZN 20:1 on 2022-06-06; AAPL
  dividends near 0.52 (2016-02-04) and 0.82 (2020-08-07); most dividend payers show about four dividends a year; no
  event is found on a day with no change in the factors beyond the rounding noise.

### 1b. Corrections to Alpaca's adjusted closes (since version 1.2)

Alpaca's adjusted closes miss some corporate actions, and book a few spin-offs as odd split ratios. A missed one
looks like a crash or a jump of tens of percent in one night, which would hit whichever rule or twin held the stock.
`data/reference/sp500/action_corrections.csv` overrides the derived `split` and `spin_value` (never the dividend) on
the listed key and date. Each row says how its value was found: from the spun-off company's own official open when
the lab has its prices (Carrier, Otis, Viatris, Corteva), otherwise by setting that night's total return to SPY's
night return (the spun-off company is not in the lab's data). How the list was made, before any rule was run: every
night beyond plus or minus 20% of a key in a ranked month, 2016-04 to 2021-12, not shared by more than two ranked
keys, was checked by hand against the known event (earnings, deals and crashes are real; the false ones were
UTX 2020-04-03 at -70%, DowDuPont 2019-06-03 at +115% and CSX 2021-06-29 at -66%); and the known spin-offs of S&P
500 members in those years were checked one by one (Yum China, Adient, Bioverativ, Equitrans, Viatris, Organon and
Kyndryl were missing). The years from 2022 to 2026-11 were checked the same way before the held-back final was opened (Embecta from BDX and Qnity from DuPont were missing). Before E001's look (S&P 500 ranks 201 to 400, 2026-11-30) the same checks were run on that band's months and the 60 sessions before each (the twins' volatility window), with every booked event whose night stays beyond 5%: 13 rows were added, listed in research/bank/E001-plan.md. Smaller misses can
remain; they show up as false moves of a few percent on one night.

## 2. The stock panel

`qlab.stocks.panel.StockPanel` holds D sessions, B bars a session and K keys. A bar is `bar_minutes` long (30 by
default; 15 allowed). Bar b of a session covers the minutes from `09:30 + b x bar_minutes` up to, not including,
`09:30 + (b + 1) x bar_minutes`. A full session has `B = 390 / bar_minutes` bars (13 for 30 minutes); an early-close
day (13:00) has `210 / bar_minutes` (7), and `n_bars[d]` records it. Arrays are float64, NaN where there is nothing.

| Field | Shape | Meaning |
|---|---|---|
| `days`, `keys`, `n_bars`, `bar_minutes` | D, K, D, int | sessions (no time zone, increasing), keys, bars per session |
| `o, h, l, c, vw` | D x B x K | from the minute bars inside the bar: first trade's open, highest high, lowest low, last trade's close, volume-weighted price; NaN when the bar has no trade |
| `v`, `n` | D x B x K | shares and trades in the bar (0 when none) |
| `O, H, L, C, V, VW` | D x K | the daily bar: official open, high, low, official close, shares, volume-weighted price |
| `split, dividend, spin_value` | D x K | section 1a; 1, 0, 0 on days without an event |
| `night` | D x K | total return from the close of d-1 to the open of d: `O[d] / ((C[d-1] - dividend[d] - spin_value[d]) / split[d]) - 1`; NaN when either price is missing |
| `day` | D x K | `C[d] / O[d] - 1` |
| `U` | D x K | the universe (section 1), 0 or 1 |
| `rank` | D x K | the key's rank in its month's top 200 (1 = most traded), NaN if not ranked |
| `sector` | D x K | integer 0 to 8 for XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY, or -1: the sector fund whose daily close-to-close total returns over the 120 sessions before the first session of d's month correlate most with the key's (at least 80 sessions in common; otherwise -1). Computed from earlier data, fixed for the month |
| `ref` | dict of fund name to a small panel | the 21 funds on the same grid: `o, h, l, c, v, vw` (D x B), `O, C, night, day` (D); fund `night` and `day` as in `CONVENTIONS-INTRADAY.md` |
| `known` | dict of name to D (or D x K) arrays | facts published in advance: `early_close`, `fomc`, `cpi`, `empsit`, `opex` (the monthly option expiration Friday, or the session before it if that Friday is a holiday), `month_end` (last session of the month); per key `exdate` (1 when split != 1, dividend > 0 or spin_value > 0), `added` (1 on the first session of a spell), `removed` (1 on the last session of a spell) |
| `aux` | dict of D arrays | `VIX` close, `rf` (T-bill, as in `CONVENTIONS.md`) |

Constructor (tests build small panels with it): `StockPanel(days, keys, o, h, l, c, v, O, C, n_bars, bar_minutes=30,
n=None, vw=None, H=None, L=None, V=None, VW=None, split=None, dividend=None, spin_value=None, U=None, rank=None,
sector=None, ref=None, known=None, aux=None)`. Bar arrays are D x B x K with `B = 390 // bar_minutes`, daily arrays
D x K. Defaults: `n` zeros, `vw` NaN, `H` and `L` the bars' highest high and lowest low of the day, `V` the sum of
the bars' shares, `VW` NaN, `split` ones, `dividend` and `spin_value` zeros, `U` ones, `rank` NaN, `sector` -1, `ref`,
`known` and `aux` empty dicts (`aux["rf"]` defaults to zeros). The constructor computes `night` and `day` from `O`,
`C`, `split`, `dividend` and `spin_value` (section 2's formulas; `night[0]` is NaN). Each `ref` entry is a
`FundRef(o, h, l, c, v, vw, O, C, night, day)` with D x B and D arrays.

`known` may be read ahead: `exdate` up to 5 sessions before its day (dividends and splits are declared weeks ahead),
`added` and `removed` up to 2 sessions before (S&P announces changes days ahead; the list has effective dates
only), the calendar flags any time. No other field may be read before it exists.

Helpers that belong to the engine (a rule cannot call them; on the rules view they raise `RuntimeError`):
`fill()` (D x B x K, the price a market order sent at the start of bar b gets before costs: for b = 0 the official
open `O[d]`; for b >= 1 the first trade price in bar b, or if the bar has none, the last trade price earlier in the
day, or if none, the first later trade of the day; NaN on a day the key has no daily bar) and `close_fill()` (D x K:
the official close `C[d]`, or the day's last trade if C is missing).

`build_stock_panel(start, end, bar_minutes=30, keys=None, history_from=None)` builds the panel for the sessions from
`history_from` (default `start`) to `end`; `keys` defaults to every key with `U = 1` on any session of the span.
Bars are built once from the 15-minute files and cached per year and bar length in
`data/cache/stocks/bars<bar_minutes>/<YEAR>.npz` (with the list of keys and a hash of the inputs; a cache whose
inputs changed is rebuilt). The builder refuses a panel that would need more than 3 GB.

`for_rules()` returns the read-only rules view. `slice_days(a, b)` and `copy()` as for the minute panel.

## 3. What a rule may know

A rule returns two arrays: `W` (D x B x K), where `W[d, b, k]` is the fraction of capital held in key k during bar b
of day d, and `N` (D x K), where `N[d, k]` is the fraction held from the close of day d to the open of day d+1. The
order in time is: night of d-1 (N[d-1]), bar 0 of d, ..., bar B-1 of d, night of d (N[d]).

- `W[d, b]` may use: every field of earlier days; bars 0 to b-1 of day d; `O[d]` and `night[d]` only from b = 1;
  `U`, `rank` and `sector` of day d; `known` within its read-ahead limits; `ref` under the same rules as the stocks.
- `N[d]` is decided at 15:45 (12:45 on an early-close day), in time for a closing-auction order. It may use the bars
  of day d that end at or before that time (bars 0 to 11 for 30-minute bars; 0 to 24 for 15-minute bars), `O[d]`,
  `night[d]`, and everything `W[d, 0]` may use. Never `C[d]`, `H[d]`, `L[d]`, `V[d]`, `VW[d]` or `day[d]`, which
  include the last minutes.
- Weights are finite, 0 to 1, and sum to at most 1 across keys in every bar and every night. Weights in bars at or
  beyond `n_bars[d]` are 0.
- **Entering needs the universe**: a weight may rise above its previous value (in time order) only where
  `U[d, k] = 1` on that day. Lowering or keeping a weight is always allowed, so a stock bought while in the top 200
  may be held after it leaves.
- The engine raises `ValueError` on any breach (shape, NaN, negative below -1e-12, sum above 1 + 1e-9, a weight
  beyond the session's last bar, entering outside the universe).

**The look-ahead test** `qlab.stocks.leak.check(strategy, panel, n_points=12, deep_days=3, idle_days=2,
max_change_points=3000, seed=5)` follows `CONVENTIONS-INTRADAY.md` section 3 with these points: a decision point is
(day d, bar b) or (day d, the close). For (d, b) it corrupts bars b onward of day d, `C, H, L, V, VW, day` of day d,
every field of later days, `O[d]` and `night[d]` when b = 0, and the funds the same way. For (d, the close) it
corrupts the bars of day d that end after 15:45, `C, H, L, V, VW, day` of day d, and every later day. It does this
three times (random factors; blanking to NaN with volumes to 0; thinning half of the corrupted bars). `U`, `rank`,
`sector`, `known` and corporate actions of day d and earlier are not corrupted (corporate actions of later days
are, except where `known` may read them). `W` and `N` up to and including the point must be unchanged. Points:
random points plus the panel's last close; every point of `deep_days` days on which the rule holds something and of
`idle_days` days on which it holds nothing; every point at which the rule's weight changes (up to
`max_change_points`). A point on day d is first tried on a short panel (the 80 sessions before d to the session
after), then 400 sessions, then the full panel, each used only if the rule gives the same weights for day d on it.

## 4. Fills and returns

- A change of weight at the start of bar b is filled at `fill()[d, b, k]`; at the close at `close_fill()[d, k]`.
- Segment returns of key k: bar b < last: `fill[d, b+1] / fill[d, b] - 1`; the last bar:
  `close_fill[d] / fill[d, last] - 1`; the night after d: `night[d+1, k]` (total return, so dividends, splits and
  spin-offs are counted).
- A key with no daily bar on day d (a halt, or missing data): new weight in it that day is set to 0 and counted in
  `zeroed_weights`; a weight already held is carried with return 0 for that day.
- **A stock that stops trading.** If a held key has no daily bar on 5 sessions in a row, the holding ends on its last
  day with a bar: at that day's close price if the close was at least half of the close 20 sessions earlier (a
  takeover or a quiet delisting), or at **zero** if it had fallen by more than half (a failure: SIVB in March 2023).
  The trade table marks these trades (`ended_by`: `stopped_trading` or `failed`).
- Weights are constant while the target does not change (the drift of a holding's true weight is ignored), as in the
  other engines.

## 5. Costs

- Traded value at each transition: `|new weight - old weight|`, per key.
- Cost per side for key k: `max(floor, half_spread) + extra`, with `extra` = 0.35 basis points (SEC fee on sales and
  slippage, as for the funds) and `floor` = 0.15 basis points.
  - `half_spread` comes from `data/reference/sp500/half_spread_bps_stocks.json` (made by
    `qlab.data.stocks.summarise_spreads`): `rest` for later bars and the close, for the key's year, or the nearest
    sampled year (the earlier on a tie).
  - **For a trade at the official open (bar 0), since version 1.4:** the same as the closing auction, the key's
    `rest` half-spread. (Versions 1.0 to 1.2 charged the 09:31 quoted `open` half-spread; version 1.3, never used for a
    run, charged a measured auction gap; see the change lists.)
  - Without a measured value: half of a one-cent spread at the day's open, `0.5 x 0.01 / O[d, k]`.
- `qlab.stocks.costs.StockCostModel(..., open_rule="rest_like_close")` with `scaled(k)`; `StockCostModel.measured(path, open_rule=...)` loads the spread table. `open_rule="rest_like_close"` is version 1.4's charge at the open (the default); `open_rule="quoted_open"` is the charge of versions 1.0 to 1.2 (the 09:31 quoted `open` half-spread, else `rest`, else half a cent), kept so that round 1 can be re-costed for information. Every result is also reported with costs doubled.

## 6. Daily results

- The night segment of day d holds `N[d-1]`. Its excess return is the sum over keys of
  `N[d-1, k] x (night[d, k] - rf_night[d])`, minus the cost of the transition at the close of d-1, where
  `rf_night[d] = rf[d-1] x (calendar days from d-1 to d) / 360` as in `CONVENTIONS.md`. Cash earns the T-bill rate,
  so its excess is 0.
- Bar segments: the sum over keys of `W[d, b, k] x` the bar's return, minus that transition's cost. No interest
  accrues inside a session.
- The day's net excess return is the product of `(1 + segment)` over its night and its bars, minus 1. Means, Sharpe
  ratios and Newey-West t-statistics are on these daily numbers over every session of the scored stretch, days with
  nothing held included, exactly as in `CONVENTIONS.md`.
- `qlab.stocks.engine.run(W, N, panel, costs=None)` returns `daily_excess`, `daily_gross_excess`, `daily_cost`,
  `exposure` (mean total weight over the day's segments), `turnover`, `trades`, `zeroed_weights`.

## 7. Trades

A trade is a run of consecutive segments (in time order: nights and bars) with a non-zero weight in one key. One row
per trade: `key`, `entry_day`, `entry_at` (bar number, or `close`), `exit_day`, `exit_at` (the bar or close at which
it is sold), `segments`, `nights`, `weight` (mean), `gross` (compounded return over the run, dividends included),
`ret` (gross minus one entry and one exit at the rates of those transitions), `ended_by` (`rule`, `stopped_trading`,
`failed`, `end_of_panel`). As in the other engines, the trade table does not add up to the daily series; gates use
the daily series.

## 8. Summary numbers

`qlab.stocks.metrics.summarize(result)` gives the fields of `CONVENTIONS-INTRADAY.md` section 8 (with
`avg_minutes_held` replaced by `avg_segments_held` and `avg_nights_held`), plus `distinct_keys_traded` and
`share_of_pnl_top5_keys` (how much of the net result the five most profitable keys provide).

## 9. The coin-flip twin: same moments, random stocks of the same riskiness

`qlab.stocks.twins.stock_swap(W, N, panel, rng, match="vol_quintile")`: each of the rule's trades, taken in order of
entry, is moved to a key drawn uniformly at random from the eligible keys, where eligible means: in the universe at
the trade's entry, with a price at the entry (a daily bar that day), not held by the twin at any segment the trade
spans, and, with `match="vol_quintile"`, in the same **volatility quintile** as the rule's key on the entry day.
The moved trade keeps its entry, its exit and its weights, segment by segment. If the drawn key stops trading during
the span, section 4's rule ends the twin's trade.

- **Volatility** of a key on day d: the standard deviation of its daily close-to-close total returns
  (`(1 + night) x (1 + day) - 1`) over the 60 sessions before d, with at least 40 of them present; otherwise unknown.
  The quintiles are those of the keys in day d's universe whose volatility is known (quintile 1 the calmest).
  It uses earlier days only, like everything a rule could have known.
- From version 1.7 the quintiles are measured on the whole panel, history included, and then cut to the scored
  sessions (`twin_test(..., quintiles=...)`, passed by `qlab.research.league4.run_scored` by default). Before 1.7 they
  were measured on the scored slice alone, so the first ~40 sessions of each stretch had no volatility and drew from
  every volatility level.
- If the rule's key has an unknown volatility, the twin draws from the eligible keys with unknown volatility, or,
  if there are none, from all eligible keys. If the rule's quintile has no eligible key left, the twin draws from
  the nearest quintile that has one (the calmer one on a tie). If no key at all is eligible, the trade is dropped from
  that twin and counted.
- Why matched: the stocks a reversal or momentum rule picks are often the jumpy ones. In a rising market a jumpy
  stock beats a random one through its sensitivity to the market alone. A twin of the same riskiness makes the
  coin flip fair: the rule wins only by picking better stocks of the same kind.

The twin therefore has the rule's timing, exposure, number of positions, holding times and riskiness, and differs
only in which stocks it holds. `match="none"` (any eligible key) is also computed and reported, never deciding.

`twin_test(W, N, panel, costs, n=500, seed=3, match="vol_quintile", null_weights=None)` returns the fields of
`CONVENTIONS-INTRADAY.md` section 9 (`kind` is `stock_swap` or `custom`; `p_value = (1 + twins whose mean net daily
return is at least the rule's) / (1 + n)`), plus `dropped_trades` and `match`. A custom twin
(`null_weights(panel, rng) -> (W, N)`) is used only when a draft names one, for a question about timing rather than
choice. A draft may also ask for `day_shuffle_trades` (same stocks, other days within the year) as a second,
reported twin.

**Market sensitivity is also reported:** the rule's beta and its alpha against SPY's daily excess return (ordinary
least squares on the scored days, Newey-West t-statistic for the alpha, lags as in section 6), as
`beta_spy`, `alpha_annual`, `alpha_t` in the summary. Reported, not deciding.

## 10. The strategy contract

A rule is an object with `name`, `params`, `bar_minutes` and `weights(panel) -> (W, N)`; optional
`null_weights(panel, rng)` for a custom twin. Base class `qlab.stocks.base.StockStrategy(**params)`, which rejects
unknown parameters. The rule gets the rules view only.

## 11. Limits of version 1

- Market orders only (at the first trade of a bar, the official open or the official close); no limit or stop
  orders; a "stop" means "sell at the start of the next bar".
- Bars are 30 (or 15) minutes, so a rule reacts at most every 30 (or 15) minutes.
- The member list has effective dates, not announcement dates. Its known gaps (seven spells whose early sessions have
  no bars under the list's ticker, in `gaps.json`) are left out of the universe for those months.
- Spreads are sampled on two sessions a year; costs for a stock in between are the sampled year's.
- Ex-dividend and split days are found from rounded adjusted closes; a dividend below the noise threshold is missed.

## Changes from version 1.0 to 1.1 (2026-11-29, before any league-4 rule existed)

1. The stock-swap twin draws from the same volatility quintile as the rule's stock (section 9). The literature notes
   of 2026-11-29 warn that the losers a reversal rule buys are high-volatility stocks, which beat random stocks in a
   rising market through market sensitivity alone. The unmatched twin is still computed and reported.
2. The summary reports beta and alpha against SPY (section 9).

## Changes from version 1.1 to 1.2 (2026-11-29, before any league-4 rule was run)

1. Section 1b: the corrections table for corporate actions Alpaca's adjusted closes miss.
2. Clarifications, where the independent tester and the builder found the page loose; the engine already does each,
   and `research/drafts/league-4/ENGINE-NOTES.md` gives the details:
   - **A stopped holding** (section 4) ends at the close of its last day with a bar; from then the money is cash. A
     failure's loss is booked in that day's last bar (E3). The close 20 sessions earlier is put on the same share
     basis; with no such close in the panel, the ending counts as a failure (E4, E5).
   - **A day without a daily bar** (section 4): nothing in that key can be bought or sold that day; the held weight
     waits for the next moment that can be filled, and the move across the gap is counted in the first night after
     it (E1, E2).
   - **What a rule may read** (sections 1 and 3): `U`, `rank` and `sector` of day d and earlier only; the look-ahead
     test corrupts later days' values (L3). `aux` of day d is corrupted at every decision point of day d, because the
     VIX close is published after the close (L4). Short panels in the test end five sessions after the day, so
     `known`'s read-ahead fits (L1).
   - **Funds** (section 2): a fund's `day` is open to close, `C / O - 1` (P8).
   - **Corporate actions** (section 1a): a split ratio is snapped to p/q only when p/q is within the rounding noise or
     0.1% of the observed ratio, otherwise the observed ratio is kept (A3); below $10 the rounding noise is smaller
     than a cent's share (A7).
   - **The twin** (section 9): volatility is the sample standard deviation (n - 1); a key held by the twin just before
     or just after a trade is not eligible, so the twin's trades never merge (T1); a resize needs the universe like an
     entry (T2); when no known quintile has an eligible key, keys of unknown volatility are used (T5).

## Changes from version 1.2 to 1.3 (2026-11-29, after league 4's round 1, on the owner's yes)

1. **Orders filled at the official open pay the measured cost of the opening auction** (section 5), not the quoted
   half-spread one minute after the open. Round 1 showed the old charge decides any rule that trades at the open
   every day (`research/reports/league-4/round1-notes.md`), and an auction order does not cross a quoted spread. The
   change was put to the owner because it would move a result already seen, and he answered "Yes, both"
   (`research/drafts/league-4/APPROVED.md`). It applies to every rule from round 2 on; round 1 is not re-judged.
2. **How the window was chosen**, before any value was looked at for the decision: the shortest of 1, 2 or 5 seconds
   from 09:30:00 that had a valid quote for at least 95% of keys on a pilot session (2018-03-22, 40 keys: all three
   had 95%). The shortest window mixes in the least price movement after the open. A first try with ten seconds from
   09:30:05 was dropped for that reason after one stock, before the sample ran.

## Changes from version 1.3 to 1.4 (2026-11-29, before any run under 1.3, on the owner's choice)

1. **Orders at the official open pay what the closing auction pays** (section 5): max(floor, `rest` half-spread) +
   0.35 bp. The 1.3 measurement (2,285 opens, 2016-2021) found the open a median 9.8 bp from the midquote one second
   later, in both directions, and a signed average of -1.1 bp (standard error 0.5 bp). The absolute gap that 1.3 had
   written down counts the price noise of the first second as a cost, and an auction order crosses no quoted spread.
   The owner chose, among three options put to him, to charge the open like the close
   (`research/drafts/league-4/APPROVED.md`). The measured samples and summary stay in `data/reference/sp500/` as the
   evidence. No run used version 1.3.

## Changes from version 1.4 to 1.5 (2026-11-29, before the held-back final; found by the round-2 audits)

1. **A day whose bars stop early is missing for that key.** Alpaca's history has sessions where many keys' 15-minute bars
   end in the morning although their daily bar shows a normal day (2021-10-25: 119 universe keys; 2022-01-26: 25;
   2022-03-08: 130; one key-day in 2016-2019). If a key has a daily bar but no bar with a trade at or after the last bar
   that ends by the 15:45 decision (bar `n_bars - 2` for 30-minute bars), all of its bars that day are treated as missing
   (no trade). Its 15:30 price is then undefined, so no rule can pick it that day from a stale morning price. Its daily
   open and close are unchanged.
2. **A daily bar with no volume is no daily bar.** Alpaca stores placeholder bars with zero volume on halt days and
   after some delistings (BIIB 2020-11-06 and 2023-06-09; INFO 2022-02-28; ATVI 2023-10-13). Such a day now counts as
   a day without a daily bar (section 4): nothing can be bought or sold, a held weight is carried, and the move across
   the gap is counted at the next real session. Before this, a holding could be sold at the placeholder price during a
   halt.
3. Round 2 is re-run under 1.5 (a data fix, not a new trial) and the audits are repeated before the final is opened.
   (This item first said the two fixes "can only make results worse or leave them unchanged". That was wrong: removing a
   stale candidate changes which stock is picked, which can go either way; in the re-run all four rules rose by 0.01 to
   0.27 points a year. Corrected on the D09 audit's finding.) Also caught by the rule: RCL 2020-03-13 and VRTX
   2019-10-21 (bars ending before the decision on a day with a normal daily bar).


## Changes from version 1.5 to 1.6 (2026-11-29, before the held-back final; found by the D08 re-audit)

1. **On an outage day the daily bar is not used either.** On 2021-10-25 and 2022-03-08 the keys whose bars stop early
   also have daily bars with a median of about 10% of their usual volume and a third of their usual range: Alpaca's
   daily bar was built from the same cut-off data, so its close is likely a morning price. So a key-day whose bars stop
   early (1.5, item 1) **and** whose daily volume is below 40% of its median daily volume over the 20 sessions before
   counts as a day without a daily bar (1.5, item 2's treatment). On 2022-01-26 the 25 keys' daily bars are normal
   (median 80% of usual volume), so only their bars are cleared, as in 1.5. This is a test of the data, not something a
   rule reads.
2. **The fill when a day has a daily bar but no traded bar** (section 2, `fill()`): with no trade anywhere in the day,
   the price is the official open, as the engine always did. (The D08 re-audit read "the official close" there; the
   difference was 5e-8 a year.)
3. **A purchase at the close of a key's last real session** (the session before it stops trading, section 4) is no
   trade: the holding would end at that same close, so nothing is bought, charged or counted. This is what the engine
   does; the D06 re-audit read it the other way (one trade, 2021-08-02, L Brands' last session before its
   Bath & Body Works rename; 0.17 bp on one day).
4. **`known` flags on a day without a daily bar** (`exdate`, `added`, `removed`) still come from the event records
   (corporate actions and membership spells), never from the missing bar: a dividend, split or spin-off dated on an
   outage or halt day is flagged as usual. This is what the engine does; the D08 re-audit asked for it in writing.

## Changes from version 1.6 to 1.7 (2026-11-30, after league 4's final, on the owner's yes)

1. **The twins' volatility quintiles are measured with the history before the scored slice** (section 9). Under 1.6
   they were measured on the slice alone, so the first ~40 sessions of each stretch had no known volatility. Twins of
   trades in those sessions drew from every volatility level, which favours a rule that picks jumpy stocks a little
   (the D09 red-team memo, section 10). Found by the red team; the owner said yes to fixing it on 2026-11-30 ("Yes, fix
   them", the bot's list of remaining review fixes, which named it). Improvement bank entry B008.
2. **What is not re-run.** League 4's rounds and its once-only final stay under 1.6 as published (`run_round` and
   `run_final` pass `twin_vol_history=False`). Re-scoring the final would open its held-back data a second time, and no
   verdict could change: every league-4 rule that failed its twins also failed another condition. New leagues, and the
   stock bot's weekly live test against 500 twins, use 1.7.
3. **Nothing else changes.** The panel's own rules (sections 1 to 8) are as in 1.6, so a panel still records
   `conventions: 1.6` in its meta and its data fingerprint is unchanged.

## Long-short paper research (card H043)

Added 2026-12-12 with the build of card H043 (Stack 2, `research/hypotheses/H043-long-short-stock-stack.md`), as its
build contract allows. It applies only to that card's paper research, which runs on the long-short engine
(`engine: stocks_ls`) and holds short positions on paper. Sections 1 to 11 are unchanged and still govern every other
stock test, long only. The card is the specification. This section states its rules R7 to R9 in plain words. "S*" is
the first session of the card's scored window, and a "segment" is a night or a day.

**R7. The stack: shares, netting, the band, the cap and Rule 201**

- **Shares.** Each of the nine sleeves gets 1/9 of capital.
- **Target.** A stock's target weight for a segment is the sum over the sleeves of 1/9 times the sleeve's weight in
  it, with its sign. A long in one sleeve and a short in another cancel. A live sleeve's weights add up to 1 in size
  (0 when it is in T-bills), so the sizes of the targets add up to at most 1.
- **Held weights.** Nothing is held before the day segment of S*. Then, at each opening auction in time order, starting
  from the weight held over the night before:
  1. **Band.** A stock is moved to its target only if the two differ by at least 0.0002 (0.02% of capital). Otherwise
     it keeps its weight.
  2. **Cap.** If the sizes of the weights then add up to more than 1, every stock whose weight is larger in size than
     its target is set to its target.
  3. **Rule 201.** A stock restricted that morning (R8, item 5) cannot get a new or larger short. If the steps above
     would leave it below both its previous weight and zero, it is set to the lower of the two. So a short can be
     reduced but not enlarged, and a long can be sold down to zero but not turned into a short.
  4. **No daily bar.** A stock without a daily bar that day keeps its weight. Nothing in it is traded that day
     (section 4).
- **Nothing is queued.** A change that is blocked or skipped is not saved for later. Each morning the held weight is
  compared with the target in force then. A short blocked by Rule 201 is placed at the first open without a
  restriction, if the target still asks for it.
- **The order of the steps.** The steps run in that order. Steps 3 and 4 can only move a weight toward zero or leave it
  as it is, so the sizes of the book's weights add up to more than 1 only through stocks without a daily bar.
- **Universe.** Each sleeve's legs keep the universe rule (card R2). Netting can raise the stack's position in a stock
  that has left the universe, when another sleeve's offsetting position ends. That is allowed, and the build reports
  how often it happens.
- **Cash.** The part of capital the longs do not use, 1 minus the sum of the positive weights, earns the T-bill rate.
  The proceeds of short sales earn nothing (R8, item 3).

**R8. Costs of trading and of shorting**

1. **Trading.** Every change of weight at an opening auction pays, per side, on the size of the change:
   max(0.15 bp, the stock's half-spread) + 0.35 bp. This is section 5's charge at the open since version 1.4.
   - The half-spread is the stock's `rest` value for the year from `data/reference/sp500/half_spread_bps_stocks.json`,
     cut to the years up to 2021 as the stock runner cuts it. The run keeps the cut table beside it as
     `half_spread_bps_stocks.to2021.json`, and the model is `StockCostModel.measured(..., open_rule="rest_like_close")`.
   - A year without a value uses the nearest year sampled, the earlier on a tie. A stock with no value up to 2021 uses
     half a cent over the day's open price.
   - Buys, sells, short sales and covers pay the same. For these stocks it comes to about 1 bp a side. The
     opening-auction table (`open_auction_bps_stocks.json`) is not used.
2. **Borrow fee.** 1% a year on the value sold short, by calendar days. Each night charges 0.01 x (calendar days since
   the session before) / 360 x the total size of the short weights. The lab has no borrow data, so the fee is set high
   on purpose.
3. **No interest on the proceeds of a short sale**, as in a retail account. Each night also charges the T-bill rate of
   the session before x (calendar days since it) / 360 x the total size of the short weights.
   - So, net, a short earns its weight times the night's return, with no cash credit, less the borrow fee.
   - Cash the longs do not use earns T-bills, as everywhere.
4. **Dividends and spin-offs** are paid by the shorts. The night returns are total returns, so they include them.
5. **SEC Rule 201.** A stock is restricted at the opening auction of session t if either:
   - (A) its low on t-1 was 10% or more below the close before it, that close put on t-1's share basis as the panel's
     night return does: L[t-1] / ((C[t-2] - dividend[t-1] - spin_value[t-1]) / split[t-1]) - 1 <= -0.10. If t-1 or
     t-2 has no daily bar, (A) uses the last close before t-1. With no bar on t-1, (A) cannot trigger.
   - (B) its open on t is 10% or more below the previous close, that is, its night return into t is -10% or worse.
6. **Easy to borrow.** All 200 stocks are assumed borrowable at 1% on every day, with no recalls and no failed locates.
   This is a stated limitation of the card.
7. **Doubled costs (G4)** double the trading cost and the borrow fee. The T-bill charge stays the same.
8. **First and last sessions.** The first positions pay an entry cost at S*. A position still open on 2021-12-31 pays
   no exit cost.
9. **The later looks.** The lockbox look charges by the same rule from the full table (which also holds 2022 to 2026).
   The look at ranks 201 to 400 uses `half_spread_bps_ranks201-400.json` by the same rule.

**R9. Halts, stopped trading and trades**

- **Halts.** A stock without a daily bar on a session is not traded that day. Its weight is carried, and the move
  across the gap counts in the first night after it (section 4).
- **Stopped trading.** Section 4's rule, for longs and shorts alike.
  - If a held stock has no daily bar on 5 sessions in a row, its holding ends at the close of its last day with a bar.
  - It ends at that close if the close was at least half of the close 20 sessions earlier.
  - It ends at zero if the stock had fallen by more than half (a failure). A short in a failed stock is therefore
    covered at zero and gains its whole value.
  - From then on the stock's weight is zero in every sleeve until that sleeve's next decision. The freed share earns
    T-bills.
- **Trades** are counted for G1 and the trade table. A trade is a run of consecutive segments in which one stock's held
  weight is not zero and keeps one sign. A switch from long to short ends one trade and starts another.
