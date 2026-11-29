---
id: H020
title: Own SPY from the next open to the next close after a down day on unusually high volume
family: liquidity_provision
status: CARD
novelty: transplant
strategy: high_volume_down_day
params:
  symbol: SPY
  window: 20
  ratio: 1.5
  hold: day
'null': custom
t_hurdle: 3.0
registered: '2026-11-28'
neighbors:
- label: volume above 2.0 times its median
  params:
    ratio: 2.0
- label: 60-session median
  params:
    window: 60
- label: hold from the next open to the open after (adds one night)
  params:
    hold: open_to_open
post_publication_from: '1993-01-01'
sources:
- Campbell, Grossman & Wang (1993), QJE 108(4)
- Llorente, Michaely, Saar & Wang (2002), RFS 15(4)
- Connolly & Stivers (2003), JF 58(4)
- Medhat & Schmeling (2022), RFS 35(3)
- Gervais, Kaniel & Mingelgrin (2001), JF 56(3)
- Wang, Qian & Wang (2018), IRFA 58
- Kang (2023), Applied Economics 55(46)
---

## Why this card exists
A mean-reversion test with a published reason to expect it. Campbell, Grossman and Wang (1993) find that daily
index returns reverse more after high-volume days: a price fall on heavy volume is more likely to be someone
selling for their own reasons, and the market makers who take the other side are paid by a higher expected
return afterwards. This card buys SPY the morning after a down day on unusually high volume.

## Originality
Transplant. The published result is about stock indexes and large stocks, measured with market-wide or
stock-level volume, on data before 1993. This card moves it to an ETF, with the ETF's own volume as the
measure, traded only in the auctions, on 1993 to 2021 data. The notes found no published test of this
relation on ETF volume. Using ETF volume is a real change of variable, not a detail (see "Why it may fail").

## Mechanism
Who is on the other side: liquidity traders, investors who sell because they need cash or must cut risk, not
because they know something. Market makers and other risk-averse buyers absorb the selling and demand a
discount for holding the extra inventory. The discount fades as they unload it, so prices recover (CGW, as
recorded in the 2026-11-28 conditional-reversal note, topic 1).

Why volume matters: a fall on light volume is more likely to be a price change on news, with few forced
trades; a fall on heavy volume is more likely to be a large non-informational sale. Llorente, Michaely, Saar
and Wang (2002) sharpen this: volume from hedging or risk-sharing produces reversal, volume from informed
trading produces continuation. For an index, which has little private information, the hedging kind should
dominate.

Why it would persist: liquidity needs arrive whether or not anyone wants to sell, and the capital to absorb a
large sale is limited on exactly those days.

## Prediction
When SPY closes down on a session whose volume is more than 1.5 times the median volume of the previous 20
sessions, SPY from the next open to the next close earns more, after costs and in excess of the T-bill rate,
than the same holding after other down days in the same year. The sleeve also earns a positive regression
alpha against holding SPY.

## Rules
Parameters of `high_volume_down_day`:
- `symbol`: the fund traded (SPY).
- `window`: the number of earlier sessions whose median volume is the yardstick (20; session t itself is not
  included).
- `ratio`: how many times the yardstick the day's volume must exceed (1.5).
- `hold`: `day` holds only the next day segment (open to close). `open_to_open` holds from the next open to the
  open after it (the next day segment plus the following night).

Inputs at session t:
- Down day: adjusted close[t] < adjusted close[t-1] (total-return adjusted, from `CONVENTIONS.md`, so an
  ex-dividend drop is not a down day). An unchanged close is not a down day.
- Volume ratio: V[t] / median(V[t-20], ..., V[t-1]), where V is the raw daily share volume of the fund.
- Signal at t: a down day and a volume ratio strictly greater than `ratio`.

Segments earned, with `hold` day (baseline). If the signal is on at t, the fund is bought in the opening auction
of t+1 and sold in the closing auction of t+1. Return earned: day[t+1] only. In engine terms: the weight of
day[s] equals the signal at s-1; every night weight is zero. If the signal is also on at t+1, day[t+2] is held
too, but the fund is still sold at the close of t+1 and bought again at the open of t+2: two separate one-day
trades, each paying its own costs. A repeat signal never adds size.

Segments earned, with `hold` open_to_open (neighbour). If the signal is on at t, returns earned are day[t+1]
and night[t+2]: bought at the open of t+1, sold at the open of t+2. In engine terms: the weight of day[s]
equals the signal at s-1, and the weight of night[s] equals the signal at s-2. If the signal is on at t and at
t+1, the holdings join into one trade with no sale in between.

Why the rule is strict: the day's final volume is not known until after the close, so no decision can use V[t]
before the close of t. The signal is computed after the close of t from the finished bar and traded at the next
open. This is not a near-close strategy (`near_close_proxy = False`). The sale at the close of t+1 in the
baseline needs no data at all: it is fixed in advance.

Start of the data. The test starts on 1993-01-29. A volume ratio needs 20 earlier sessions of volume (60 for
that neighbour), and a down day needs one earlier close. Before that there is no signal and the bot holds cash.

Missing values. If V[t] is missing or zero, or any volume in the window is missing or zero, or either close is
missing, there is no signal at t. The median is never computed from a partial window. (Zero volume is also a
data-validation failure, so this should not occur.)

End of the test. A signal on 2021-12-31 would trade on the first lockbox session; it is not part of the
pre-lockbox test.

Position size: 100% of the bot's capital in the fund on the held segments; cash otherwise.

## When each input is known
- Closes of t-1 and t: after the close of t.
- V[t], the day's final volume: only after the close of t, from the finished daily bar. The live tick reads it
  in the pre-open phase of t+1 and must fail closed (no order) if the bar for t is missing or stale.
- V[t-20] to V[t-1]: known since earlier sessions.
- The order for the open of t+1 therefore uses only data up to the close of t, as the engine requires for
  day weights.

## Baseline parameters and why
- Volume relative to its own recent level: the literature measures "unusual" volume against the volume's own
  trend, because volume grows over decades (notes, topic 1; CGW's exact detrending method is UNVERIFIED in the
  notes). SPY's volume grew enormously from 1993 to 2021 as the fund grew, so a fixed level would mean nothing.
  A ratio to a recent median removes that growth.
- 20 sessions: about one month, enough to set a normal level while still following the fund's growth. It is
  the same window as the band cards (H017, H018).
- The median, not the mean: one huge day (an option-expiration or index-rebalancing day) would lift a mean for
  a month afterwards; the median ignores a single outlier.
- 1.5 times: one plain setting meaning "half again as much as normal". It was set before any return was seen;
  the count of signals it gives (below) was checked only for feasibility.
- Down day measured close to close: CGW's dependence is in daily close-to-close returns.
- Hold the day segment only: the strict rule cannot earn the night right after the signal (night[t+1]), because
  that night begins at the close of t, before the volume is known. The first segment a strict rule can earn is
  day[t+1], the part of the next close-to-close return that is still available. Holding the next night as well
  would mix in the overnight effect, which the lab tested and rejected on its own (H001); that version is a
  neighbour.

## Coin-flip twin
Custom: keep "down day", randomise "high volume". The question this card asks is whether volume adds anything,
so the twin keeps down days and chooses among them at random.

Exactly: the eligible pool is every session t in the test period that is a down day, has a defined volume
ratio, and is followed by a session t+1 that is also in the test period. For each calendar year y, let n(y) be
the number of strategy signals with t in year y. A twin draws n(y) sessions uniformly at random, without
replacement, from the pool sessions of year y, for every year, and holds after each drawn session exactly as the
strategy does (the same `hold` rule, the same separate one-day trades). The strategy's own signals are part of
the pool, so a twin can draw some of them. 500 twins, the runner's standard number for custom twins.

Drawing within each year keeps the twins in the same market periods as the strategy: high-volume falls cluster
in crises, and a twin drawn from the whole sample would spread into calm years, which would credit the
strategy for being in crisis years rather than for volume. The runner also reports the generic time-shift
twins.

## Neighbours (declared before any run)
- Ratio 2.0: a stricter "unusually high". It will give fewer signals than the 632 at 1.5; that number has not
  been counted.
- A 60-session median: a slower yardstick, about three months.
- Hold from the next open to the open after: adds night[t+2], to see whether the effect lasts longer than the
  first day segment.

## Expected trades, costs and feasibility
About 22 signals a year (632 in 28.9 years before the lockbox; see the counts below). In the baseline every
signal is one trade, so about 632 trades. Cost: 3 basis points a round trip, about 66 basis points of capital a
year. The feasibility rule wants a gross edge of at least 9 basis points a trade.

Every baseline trade opens and closes on the same day. That is a day trade under broker rules. At about 22 a
year it is well inside any limit, but the current rule at the chosen paper broker must be checked before this
runs live (MASTER-PROMPT section 12).

Capacity: SPY's opening and closing auctions are very deep. Opening-auction slippage on volatile mornings
after a sell-off may be larger than the cost model; it must be measured.

## Why it may fail
- The weekly evidence has the opposite sign. Connolly and Stivers (2003) find that weekly index returns
  continue after weeks of unexpectedly high turnover and reverse after low-turnover weeks. In stocks, high
  turnover goes with one-month momentum (Medhat and Schmeling 2022), and unusually high volume predicts rising
  prices for a month (Gervais, Kaniel and Mingelgrin 2001). "High volume means it comes back" is not settled.
- The evidence has decayed. Out of sample, volume-return predictability in the US was mostly before 2000 and
  small (Wang, Qian and Wang 2018). Stocks with more ETF ownership show weaker volume-conditioned reversals
  (Kang 2023), which suggests the effect has faded as ETFs grew.
- ETF volume is not market volume. The published tests use exchange-wide or stock-level volume. SPY's volume
  also moves with its asset growth, with how much it is used for hedging, and with mechanical events such as
  option expirations and index rebalancing days. Those spikes carry no story about forced selling. This card
  does not exclude them, because excluding them after the fact would be a filter; it is a known weakness of
  the proxy. In SPY's first years (1993 to 1996) volume was thin and lumpy, so "unusual" volume then is noisy.
- The graveyard. H002 ("hold SPY overnight after a down day") was REJECTED on G2, G3, G4, G5, G8 and G9, and
  H008 ("buy SPY after a sharp fall") on G2, G8 and G9. This card is not H002 with a volume filter: it earns a
  different segment (the next day segment, not the night), and its condition is the published interaction
  that the CGW mechanism predicts, written down before any related test of it. But anyone reading the
  registry should know that plain down-day reversal in SPY has already failed in this lab.
- Losses arrive together. High-volume falls cluster at the start of crashes, when reversal strategies take
  their worst losses (Khandani and Lo; Drechsler, Moreira and Savov; 2026-11-28 band note, topic 4). A few
  sessions in 2008 and 2020 may decide the result.
- Crowding: "buy the capitulation day" is a staple of trading videos, so it is assumed competed away until our
  data says otherwise.
- One day segment a trade earns only part of any reversal: whatever comes back overnight after the signal is
  missed.

## t hurdle
3.0. CGW (1993) is peer-reviewed, but this card does not replicate it: it changes the volume variable (ETF
volume for market volume), turns an autocorrelation result into a long-only trading rule, and uses a threshold
of its own. That is a transplant, a new test, so the higher bar applies.

## Tombstone
Kill rules from the bootstrap. A written review if measured opening-auction slippage exceeds 1.5 times the cost
model, or if the live signal rate over a year is below half or above double the backtest rate of about 22 a
year (a sign that SPY's volume means something different now).

## Sources note
All sources are in `research/papers/2026-11-28-conditional-and-relative-value-reversal.md` (topic 1), read as
abstracts or index records only. CGW's sample period, its detrending method and its coefficient sizes are
UNVERIFIED (the full text could not be opened); its sample ends before 1993, so `post_publication_from` is
1993-01-01 and the whole test lies after it. Khandani and Lo and Drechsler et al. are in the 2026-11-28 band
note (topic 4).

## Feasibility counts (no returns were looked at)
Counted by the lead agent from closes and volume only: SPY down sessions with volume above 1.5 times the median
of the prior 20 sessions number 632 in 28.9 years before the lockbox, about 22 a year.
