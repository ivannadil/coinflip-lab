# Engine notes for league 4 (the stock engine, `qlab/stocks/`)

Written 2026-11-29 by the engine's builder, against `research/CONVENTIONS-STOCKS.md` version 1.1. Paper trading
only. No rule existed and no rule was run on stock prices when this was written.

Where the page is silent, ambiguous or wrong, the engine takes the most conservative reading: the one that can only
make a rule's results worse (or its tests stricter), never better. Each item says what the page says, what the
engine does, and why. Items marked **page looks wrong** are the ones the owner may want to fix in a version 1.2.

The builder's own tests are `tests/test_stocks_build.py` (they check every item below that can be checked).

## A. Corporate actions (`actions.py`, page section 1a)

**A1. A noise guard on splits.** The page: a split when `fs[e] / fs[e-1]` differs from 1 by more than 1%. The engine
also asks the change to exceed `0.01 / (the lower split-adjusted close of the two days)`, the same kind of guard the
page gives dividends. It only matters where a split-adjusted close is below $1 (a stock that later split 40 for 1).
On the 753 daily files it changes nothing: the page's rule and the guarded rule find the same 138 split days.

**A2. A noise guard on spin-offs.** The page: an event when `x[e] - 1` exceeds 0.5%. The engine also asks it to
exceed `3 x 0.01 / (the lowest of the six adjusted closes in x)`, because x is made of six rounded closes. It only
matters below about $6. On the 753 files it changes nothing: the same 31 spin-off days either way. A missed spin-off
looks like a loss to a holder, so the guard can only make results worse.

**A3. Split ratios: snapped only when a simple ratio explains them. Page looks wrong.** The page snaps every ratio
to the nearest p/q with p and q from 1 to 50. That breaks in 26 of the 138 real split days:
- Chesapeake's 1-for-200 reverse split (2020-04-15, keys `CHK_20180318` and `EXE`) has no such p/q. It would snap to
  1/50 and give a holder a false night return of +300%.
- Alpaca books some spin-offs as split factors that are not simple fractions. Honeywell 2018-10-01 (1.0110) would
  snap to 50/49 (1.0204), a false 0.93% night gain; Dell 2021-11-02 (1.9729) to 1.96, a false 0.66% loss; AIV
  2020-12-15 (9.2949) to 28/3, 0.41%; HPE 2017-04-03 and DD, DOW, DWDP 2019-04-02, about 0.14%.

The engine snaps to p/q only when p/q is within the rounding noise of the two closes (half a cent each) or within
0.1% of the observed ratio, and otherwise keeps the observed ratio. AAPL 4:1, TSLA 5:1, NVDA 10:1 and AMZN 20:1
still come out exact. About 20 spin-offs booked as splits keep an error below 0.075% for one night.

**A4. "Day e-1" is the previous row of the daily file**, not the previous session. An event after a gap in the file
is found on the first row after the gap, and its amount uses the last close before the gap. A missing `c_all` row
hides a spin-off on the row after it (it can only remove an event).

**A5. What the real files show.** The derivation finds 22 spin-off days among the 459 keys ever ranked in the top
200 (the test prints them for a check by hand: GE HealthCare and GE Vernova, Solventum, Veralto, WarnerMedia, Fortrea
and others). Honeywell on 2026-06-29 is booked by Alpaca as a 1-for-2 reverse split plus a spin-off worth $110.51 a
share; together they give a night return of -1.1%, which matches the prices. Dividends: JNJ, KO, PG and AAPL show
four a year in every full year from 2016 to 2025. AAPL gives 0.5247 on 2016-02-04 and 0.8235 on 2020-08-07, as the
page says.

**A6. A missing `c_all` file.** `corporate_actions(key)` raises `MissingSpinOffData`. With
`require_spin_offs=False` it returns spin values of 0 and says so in `attrs["spin_offs_checked"] = False`. The panel
builder raises `MissingStockData` unless it is called with `allow_missing=True`, and then lists the file in
`meta["missing"]` and sets `meta["spin_offs_checked"] = False`. (All 753 `c_all` files were stored by 2026-11-29
16:00.)

**A7. Rounding of adjusted closes. Page looks slightly wrong.** The page says adjusted closes are rounded to the
cent. In the files they keep three decimals between $1 and $10 and four below $1, so the noise is smaller than
`0.01 / price` there. The guards above use the page's bound, which is the safe side.

## P. The panel (`panel.py`, page section 2)

**P1. Bars come from the 15-minute files** (page 1.0 as revised on 2026-11-29). A 30-minute bar is two 15-minute
bars: the first open, the highest high, the lowest low, the last close, the summed shares and trades, and the
share-weighted average price.

**P2. Years without bars. Page is silent.** Bars were downloaded only for the years in each key's download plan
(from 92 days before its first ranked month to the end of its last). A key may be held after it leaves the top 200,
into a year with no bar file. Those days have a daily bar but no bars. The engine then fills every bar after the
open at the official open, and the last bar ends at the official close, so the day's whole move lands in the last
bar. A rule cannot sell such a key in the middle of the day at a better price than the open.

**P3. `fill()` when no bar of the day has a trade.** The page's chain (the bar's first trade, else the last trade
earlier in the day, else the first later trade) runs out on such a day. The engine uses the official open (the
opening print is the only known trade). On a late open (bar 0 empty, later bars traded), bars before the first trade
take that first trade's open, as the page says.

**P4. "Has a daily bar"** means `O[d, k] > 0`. A day with an open but no close uses the day's last trade as its close
(`close_fill`), as the page says. Since conventions 1.5 a daily bar with no volume is no daily bar: the builder leaves
its `O` NaN (P17), so `has_daily()`, the engine, the twins and the costs all read it the same way.

**P5. `rank`** is the month's rank for the whole month, also on days after the key's spell ended (U is 0 there). U
is the month's list and the spell together.

**P6. The known gaps of the member list (`gaps.json`).** For each of the seven spells, the months from the month of
`first_missing` to the month of `last_missing` are left out of U. None of the seven is ranked in those months, so
this changes nothing today.

**P7. Sector.** The key's daily close-to-close total return is `C[d] / ((C[d-1] - dividend[d] - spin_value[d]) /
split[d]) - 1` on the session grid; the sector funds' come from their daily files with the dividend counted
(`exact_daily_returns`). The window is the 120 exchange sessions before the month's first session. Returns that do
not exist (before 2016-01-04, where Alpaca starts) only reduce the count of sessions in common; at least 80 are
needed. So April 2016 has no sector (-1, 61 sessions) and June 2016 has one (102). A tie goes to the first fund in
the list XLB..XLY. Stored as integers.

**P8. The funds' `day`. Page is ambiguous.** The page says fund `night` and `day` are "as in
CONVENTIONS-INTRADAY.md", but that page has no `day` field (its `day_return` is close to close). The engine uses
open to close, `C / O - 1`, so that `day` means the same for a fund and a stock; `night` is the intraday page's
(previous close minus the dividend, to the open). Fund `O` and `C` are the daily file's (Yahoo).

**P9. The first night of a built panel** comes from the daily file (the session before the panel's first day). The
constructor keeps `night[0]` NaN, as the page says.

**P10. `known`.** `added` is 1 on the first session on or after the spell's start, `removed` on the last session
before its end, each only when that session is on the panel. All `known` arrays are floats, 0 or 1.

**P11. Default keys** are every key with U = 1 on any session of the whole panel, from `history_from` to `end` (not
only from `start`), so a rule's history part has the same universe as its scored part. `meta["start"]` records the
first scored session.

**P12. The 3 GB guard** is an estimate of the panel's own arrays (7 bar fields, the daily fields and flags per key,
the 21 funds). Above 3 GiB the builder raises `PanelTooLarge`, which is both a `MemoryError` and a `ValueError`. A
panel of all 459 keys from 2016-04 to 2026-11 needs about 1.2 GB with 30-minute bars and 2.1 GB with 15-minute bars.

**P13. The bar cache** (`data/cache/stocks/bars<minutes>/<YEAR>.npz`, version 2 since conventions 1.5; see P17) holds
every key with a recorded 15-minute file that year and the 21 funds (from their one-minute files). Its hash covers the
name, size and modification time of every input file. Only files recorded in `manifest15.json` count as stored, so a file still being downloaded is not
read. A missing file of a year in a key's download plan raises `MissingStockData` unless `allow_missing=True`.

**P14. The time of the night decision.** `N[d]` may use the bars that end at or before 15 minutes before the
session's end: `(b + 1) x bar_minutes <= n_bars[d] x bar_minutes - 15` (`panel.close_bars()`): 12 of 13 thirty-minute
bars, 6 of 7 on an early close, 25 of 26 fifteen-minute bars, 13 of 14.

**P15. A fund's official open and close are put on the raw scale of its bars** (a builder's error, found and fixed on
2026-11-29 after round 1, while counting D07's signals). The funds' daily files (Yahoo, `qlab.data.store`) are adjusted
for splits; their one-minute bars are raw. Until the fix the panel took a fund's `O` and `C` from the daily file as they
are. Five sector funds split 2-for-1 on 2025-12-05 (XLB, XLE, XLK, XLU, XLY), so their bars were twice their official
open and close over the whole of 2016-2025. XLF's bars were 1.231 times its daily prices before 2016-09-19 (the
real-estate spin-off, which Yahoo records as a split).
- **The effect.** A fund's return to 15:30, `(1 + night) x P / O - 1`, was about +100% in every session for five of the
  nine sector funds. Every residual of a stock in those five sectors was then about minus its beta. The rules that read
  a fund's bars are D01 and D05 with their neighbours D01.n2 to D01.n4, D05.n2 and D05.n3, and D07. Their round-1
  counts and any round-1 result on returns came from the wrong prices (`SIGNAL-COUNTS.md`, correction).
- **Not touched.** D01.n1, D05.n1, D02, D03, D04, D06 and D08 never read a fund's bars. A fund's `night` and `day` are
  ratios of prices on one scale and did not change; the engine reads only SPY's `night` and `day`. The betas and the
  sectors use the funds' daily returns. No stock was affected: every key's median gap between its first bar and its
  official open, and between its last bar and its official close, is at most 0.1% on both rounds' panels.
- **The fix.** `O` and `C` are multiplied by the product of the split ratios of every later row of the fund's daily
  file (`_later_splits`): the same rule `qlab.data.minute.check` uses to compare minute bars with the daily file.
  Every fund's median gap is now below 0.04%.
- **The guard.** The builder refuses a fund whose first bar's open or last bar's close is more than 2% from its official
  open or close in the median session (`FundScaleError`).
- **Tests.** `tests/test_stocks_build.py` section 10 (the split factors, the guard, and the nine real funds against
  their official prices). `tests/test_league4_build.py`: the residuals are centred on real data (D01's mean residual
  is 0.000 over the 71,499 eligible key-sessions of 2016-04 to 2017-09; over round 1 it was about -0.53 before the
  fix). Both tests fail with the old reading.

**P16. A day whose bars stop early is missing for that key** (conventions 1.5, item 1; the round-2 audits found it).
- **The rule.** A key-day with a daily bar and no bar with a trade in the last bar that ends by the 15:45 decision, or
  in a later bar, has all its bars cleared: `o, h, l, c, vw` NaN, `v, n` 0. That bar is `close_bars() - 1`, which is
  `n_bars - 2` on both grids: 15:00-15:30 on 30-minute bars, 15:30-15:45 on 15-minute bars (12:00-12:30 and
  12:30-12:45 on an early close). So a 15-minute panel can flag a key-day that a 30-minute panel keeps (a last trade
  between 15:00 and 15:30). Its daily `O`, `C` and `night` are unchanged, so the engine can still fill it at the open
  and the close (P3: no bars at all means the official open).
- **Where.** `bars_stop_early(panel)` after the panel is built from the cache, so the cached bars stay the files' bars.
  A day with no bars at all meets the rule's words too; clearing changes nothing there, but it is counted, as the
  audits count it. The years a key has no 15-minute file for (P2) are not counted.
- **What the panel records.** `meta["bars_stopped_early"]`: `key_days`, `universe_key_days` (U = 1),
  `universe_by_date`, `universe_cases` (when 50 or fewer), and `with_earlier_bars` (the key-days whose earlier bars
  were removed).
- **Counts on 30-minute panels** (each built over its own span, no history):

  | Span | Key-days | In the universe | Universe sessions |
  |---|---|---|---|
  | 2016-01-04 to 2019-12-31 | 2 | 1 | VRTX on 2019-10-21 (bars end at 15:00) |
  | 2020-2021 | 157 | 120 | 2021-10-25 (119), and RCL on 2020-03-13 (bars end at 15:00) |
  | 2022-01-01 to 2026-11-27 | 216 | 155 | 2022-03-08 (130), 2022-01-26 (25) |

  On 2021-10-25, 118 of the 119 had bars that stop early and one had none at all; on 2022-03-08, 104 and 26. RCL's
  2020-03-13 is a case the coordinator's list did not name.

**P17. A daily bar with no volume is no daily bar** (conventions 1.5, item 2).
- **The rule.** A daily-file row with a price (`o` or `c` above 0) and no volume (`v` not above 0) is a placeholder:
  its `O, H, L, C, V, VW` are NaN in the panel and its bars are cleared. So nothing can be bought or sold that day
  (E1), a held weight is carried, and the move across the gap is counted in the first night after it (E2). A key with
  five such sessions in a row has stopped trading (E3).
- **Where.** `no_volume(frame)` in the builder, per key, before the arrays and the sector history are filled. The
  corporate actions are still derived from the file as it is stored, so an event dated on a placeholder day stays on
  that day, and E2 puts it on the new share basis across the gap. The `StockPanel` constructor does not apply the
  rule: tests that build panels with it keep the page's defaults (`V` the sum of the bars' shares).
- **What the panel records.** `meta["no_volume_days"]`, with the same fields and `with_bars` (placeholder days that had
  bars with trades: 0 in every span).
- **Counts on 30-minute panels:** 2016-2019: 835 key-days, none in the universe. 2020-2021: 107, one in the universe
  (BIIB on 2020-11-06). 2022-2026-11-27: 664, three in the universe (INFO_20220301 on 2022-02-28, BIIB on
  2023-06-09, ATVI_20231017 on 2023-10-13). The rest are trailing placeholders of keys outside the universe, such as
  CHK_20180318 in 2020; they matter only to a holding kept after a key leaves.
- **NaN volume.** No daily file has a priced row with no recorded volume; such a row would count as a placeholder.

**P18. An outage day has no daily bar either** (conventions 1.6, item 1; the D08 re-audit found it).
- **The rule.** A key-day that meets P16's rule and whose daily volume is below 40% of its usual volume counts as a day
  without a daily bar, exactly as P17: `O, H, L, C, V, VW` NaN, bars cleared, nothing can be bought or sold, a held
  weight is carried, and the gap is counted in the first night after it (E1, E2).
- **Usual volume** (`usual_volume`) is the median daily volume of the key's own sessions before the day, read from
  the daily file: its last 20 rows with a volume above 0 before the day (placeholder rows, P17, are not sessions);
  fewer if fewer exist; with none the rule is not applied. "Below" is strict.
- **What the rule does not use.** Volumes are in raw shares, as the page says, with no adjustment for splits. No key-day
  that P16 counts in 2016-2026 has a split in its 20-session window, so adjusting would change nothing.
- **Which key-days.** Only those P16 counts: a 15-minute file for the year (not P2's years), a daily bar after P17, and
  no trade in bar `close_bars() - 1` or later, including a day with no bars at all.
- **Where.** In the builder, after the bars are read and before the sectors, `night` and the panel are built, so the
  sector history (`C_full`) and the first night lose the outage day too.
- **What the panel records.** `meta["outage_days"]`: the fields of P16's record and `by_date` (all keys). An outage
  key-day stays in `bars_stopped_early`, because its bars did stop early. `meta["conventions"]` is "1.6".
- **The cache** is not changed by this rule (it holds only bars), so `CACHE_VERSION` stays 2.
- **Counts on 30-minute panels** (each built over its own span; usual volume over each key's 20 sessions before):

  | Span | Outage key-days | In the universe | Stop-early key-days kept (universe) |
  |---|---|---|---|
  | 2016-01-04 to 2019-12-31 | 1 (2018-03-26, outside the universe) | 0 | VRTX 2019-10-21 (volume 120% of usual) |
  | 2020-2021 | 156, all on 2021-10-25 | 119 of 119 (median volume 9% of usual) | RCL 2020-03-13 (296%) |
  | 2022-01-01 to 2026-11-27 | 181, all on 2022-03-08 | 129 of 130 (median 11%) | PSX 2022-03-08 (114%); the 25 of 2022-01-26 (median 80%) |

**P19. The live decision panel** (for the stock bot, docs/STOCK-BOT.md; 2026-11-29).
- **The call.** `build_stock_panel(start, end, source=..., decision_day=T)` builds the panel a decision sees at 15:47
  on session T. `source` (a `PanelSource`) says where the inputs come from: the default reads the research caches as
  before, and the bot's `LiveSource` adds its own cache and today's data.
- **What day T shows.** Its official open, night, corporate actions, universe and sector, and only the bars that end by
  15:30 (`decision_bars`: 12 of 13 thirty-minute bars). Its high, low, close, volume, VWAP and `day`, its later bars,
  and the funds' close are NaN.
- **What later sessions show.** Only what is published in advance: universe, rank, corporate actions and the `known`
  flags. Each later session's sector is kept only inside T's month. VIX from T on is NaN, and rf stays at the last
  known rate (`mask_for_decision`).
- **Two data rules that cannot be applied on day T.** Conventions 1.5 and 1.6 use day T's volume and its last half hour,
  which 15:47 does not have. So they are applied only to earlier days. On day T a key's bars are cleared when the bar
  that ends at 15:30 has no trade, and its daily bar is kept. This can differ from the research panel only on a day
  when the research panel's 1.5 or 1.6 rules act; the replay window 2026-07-01 to 2026-11-27 has none.
- **Tests.** In `tests/test_stockbot.py` the decisions on this panel equal the research engine's weights:
  - on every session of the replay window, for D06, D08 and D09;
  - on three sessions built from the files (after a holiday, a month's first session, an early close);
  - on 2026-11-25, built from Alpaca's answers and the bot's own cache.

**The bar cache and 1.5.** The cached bars are the 15-minute files' bars, unchanged by 1.5, and both rules are applied
to them each time a panel is built. `CACHE_VERSION` is 2, so every cache written before 1.5 was rebuilt once (about
2 seconds a year). **Page looks wrong (small):** the page puts the 15-minute cache at `data/cache/stocks/bars15/`, which
is also the folder of the 15-minute source files (`qlab.data.stocks.BARS15_DIR`). No 15-minute panel has been built, so
nothing has been written there. Before one is, the cache could move to its own folder.

## E. The engine (`engine.py`, page sections 4 to 7)

**E1. A day without a daily bar: nothing can be bought or sold. Stricter than a literal reading.** The page: "new
weight in it that day is set to 0 and counted in zeroed_weights; a weight already held is carried with return 0".
It does not say whether the held weight can be lowered that day. Letting a rule sell at the last price would let it
escape a halt before the news comes out, so the engine reads "carried" strictly: the weight held before the day stays
until the first transition that can be filled, whatever the rule asks. `zeroed_weights` counts each (segment, key)
cell where the rule asked for more than could be held. A side effect: a rule that moves its money elsewhere on such
a day briefly holds a little more than 1 in total (the halted key plus the new one). Whole-day halts of large stocks
are rare, and the twins get the same treatment.

**E2. The move across a gap. Page is silent; a literal reading loses it.** After a day without a daily bar, the
page's `night[d+1]` is NaN (its `C[d]` is missing), and the page does not say what a held weight earns then. A
literal reading would give 0 and lose the whole move across the halt. The engine counts the move from the last
valuation price before the gap (the close of the last day with a bar) to the next open, with the gap's corporate
actions put on the new share basis, in the first night after the gap.

**E3. A stock that stops trading.** If a holding is carried past the close of its last day with a bar and the key
then has no daily bar for 5 sessions, the holding ends at that close, on that day, as the page says. Worth the close
(`stopped_trading`): it is sold there. Worth zero (`failed`): the part of the last bar's holding carried past the
close loses its value in that last bar, and so does anything the rule bought at that close (otherwise a rule buying
at the last close before a failure would escape it). The sale at that close is charged at its rate, in the next day's
night as every close transition is (a cash takeover costs nothing in reality, so this is the safe side). The trade
ends with the last bar of that day (`exit_at` = `close`; `gross` = -1 for a failure). After that, nothing is held in
the key until the rule's own weight in it goes back to 0, even if the data comes back; `zeroed_weights` counts the
weights the rule still asked for. A purchase made at that very close (the rule was not holding in the last bar) leaves
no trade row, because it ends where it starts; a failure's loss on it is still in the daily series. (A first version booked the ending in the night after that day; the independent
tests in `tests/test_stocks_spec.py` read the page as ending on the day itself, which is what the page says, so the
engine follows it. The two give the same total, one day apart.)

**E4. "The close 20 sessions earlier"** is the close at session L-20 of the panel (or the latest close before it),
put on the last day's share basis with the splits, dividends and spin-offs in between, so that a reverse split before
a delisting cannot hide a fall.

**E5. No close 20 sessions earlier on the panel** (a panel that starts less than 20 sessions before the last day with
a bar): the ending counts as a failure, worth zero. Built panels have a long history, so this only matters in tests.

**E6. "5 sessions in a row"** are counted on the panel. A gap that reaches the panel's end in fewer than 5 sessions is
carried with return 0 to the end (`end_of_panel`).

**E7. The night after the last day.** `N[D-1]` is checked like every weight but is not part of the daily results; the
cost of the close that starts it falls after the panel. A holding still open at the end is `end_of_panel`; its trade
row ends at the last close and its `ret` charges that exit, as in the other engines (the daily series does not).

**E8. Cost rates on a day without an open** are defined (the half-cent rule uses the last day with an open) but
never charged: under E1 nothing is bought or sold on such a day, and the ending of E3 is a sale at a real close.

**E9. Entering needs the universe** applies to every rise in time order, including adding to a holding: a rise of
more than 1e-12 at a transition on a day where U is not 1 raises `ValueError`.

**E10. Trade fields.** `gross` is the raw compounded total return (no T-bill), as the page says; `entry_at` and
`exit_at` are a bar number or `"close"`; `weight` is the mean over the run's segments.

**E11. `exposure`** is (the night's weight + the bars' weights) / (1 + n_bars); `turnover` adds the day's transitions
(the close before it and its bars).

**E12. `pnl_by_key`** (used for `share_of_pnl_top5_keys`) is each key's sum of segment excess returns minus its
costs, without compounding. The share is the five largest over the total, NaN when the total is not positive.

## L. The look-ahead test (`leak.py`, page section 3)

**L1. Short panels end 5 sessions after the day, not 1.** The page: "the 80 sessions before d to the session after".
A rule may read `known["exdate"]` 5 sessions ahead; on a panel that ends one session after the day it would give
different weights and push every such day to the full panel, which is slow. Every field of those 5 later sessions is
corrupted, except what `known` may read there, so the test is no weaker. The third try is the full panel, from its
first session to its last.

**L2. Later corporate actions are always corrupted.** The page: "corporate actions of later days are [corrupted],
except where known may read them". The engine reads this strictly: `split`, `dividend` and `spin_value` of every later
day are corrupted; only `known`'s flags within their read-ahead stay. A rule that wants an upcoming ex-date reads
`known["exdate"]`.

**L3. U, rank and sector of later days are corrupted.** Section 3 allows "U, rank and sector of day d"; section 1's
"U is known in advance and may be used on any day" is read as "on any bar of day d". (The next month's list is not
known yet, and U also shows a spell's end, which `removed` allows only 2 sessions ahead.) **The two sentences of the
page disagree.**

**L4. `aux` of day d** (VIX and rf, closing values) is corrupted at every point of day d, as in the intraday test.

**L5. Event fields are flipped, not multiplied** (a 0 multiplied stays 0): split 1 and 2 swap, dividend and spin value
0 and 0.5 swap, U 0 and 1 swap, a rank appears where there was none and goes where there was one, the sector moves to
another, and flags 0 and 1 swap. Blanking sets them to NaN (sectors to -1).

**L6. Funds** are corrupted the same way: bars from b on (from 15:45 at the close point), `C` and `day` of day d, `O`
and `night` when b = 0, everything later.

**L7. Change points** are the slots where the rule's weight changes: a bar slot is the point (d, b); a night slot is
the close before it.

## T. The twins (`twins.py`, page section 9)

**T1. No merging.** A key the twin holds in the segment just before or just after a trade is not eligible for it. The
page only excludes keys held during the trade; without this, two trades could merge into one in the twin and save a
round trip of costs.

**T2. Resizes.** A trade whose weight rises again later in its life needs the new key in the universe on those days
too; otherwise the engine would refuse the twin for entering outside the universe.

**T3. Halts in the twin's key.** Under E1 a trade that ends on a day its new key cannot be traded runs on to the next
fill; the twin counts the key as held until then.

**T4. Volatility and quintiles.** The standard deviation uses n - 1 in the denominator. The quintile of the key
ranked i (0 the calmest) among n keys of known volatility in the day's universe is 1 + floor(5 i / n); ties go by
key order. "The entry day" of a trade bought at a close is that day; its volatility uses the 60 sessions before it.

**T5. A gap in the page's fallbacks.** If the rule's key has a known quintile but only keys of unknown volatility are
eligible, the twin draws one of those (the page covers "unknown draws among unknowns, else any" and "an empty
quintile gives way to the nearest one", but not "no known quintile has an eligible key").

**T6. `twin_test`** with `match="vol_quintile"` also runs the unmatched twin with the same seed and reports it under
`"unmatched"` (never deciding). `dropped_trades` is the total over all twins; `dropped_trades_per_twin` is the mean.
It draws all n twins together, one trade at a time for all twins, so its twins are not the same random draws as n
separate `stock_swap` calls; results are reproducible from the seed. The rule's own number comes from the engine; the
twins are scored from their trades with the same arithmetic (checked against the engine to 1e-12).

**T7. `stock_swap`** returns a pair `(W, N)` that also carries `.dropped`.

**T8. `day_shuffle_trades`** moves each trade by whole days within its entry's calendar year, keeping its key, its
place in the day and its weights, to a stretch with the same session lengths; a trade still open at the panel's end
stays where it is.

## M. Summary numbers (`metrics.py`, page section 8)

**M1. Beta and alpha against SPY.** Ordinary least squares of the daily net excess return on SPY's daily excess return
`(1 + night - rf_night) x (1 + day) - 1`, over the days both exist, with a Newey-West t-statistic for the alpha
(`floor(4 x (n/100)^(2/9))` lags). NaN with fewer than 10 days or without SPY on the panel. `alpha_annual` is the
daily alpha x 252. SPY's `day` is open to close (P8).

## C. Costs at the official open (`costs.py`, page section 5, version 1.4)

**C1. The open is charged like the close** (version 1.4, the owner's choice): max(floor, the key's `rest`
half-spread for the year, nearest sampled year, the earlier on a tie) + 0.35 bp; without a measured `rest`, half a
cent over the open, even when the key has a quoted `open` value. This is `StockCostModel.open_rule =
"rest_like_close"`, the default.

**C2. Round 1's charge stays available** as `open_rule = "quoted_open"` (versions 1.0 to 1.2): the 09:31 quoted `open`
half-spread, else the key's `rest`, else half a cent, exactly as round 1 ran. The league-4 runner uses it for round 1
and 1.4 from round 2 on, and records the rule in each run (`open_cost_rule`).

**C3. Version 1.3's measured auction gap is not in the cost path.** It was never used for a run; the cost model no
longer reads `open_auction_bps_stocks.json` (the samples and summary stay in `data/reference/sp500/` as evidence), and
the runner neither snapshots nor fingerprints it. `sources` names the one file the model was loaded from.
