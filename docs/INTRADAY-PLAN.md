# Intraday track and the bot arena: a plan

Proposed 2026-11-28. **Nothing here is built yet.** It waits for the owner's go-ahead and for minute-by-minute
price data. Everything is paper trading.

## What the owner asked for (2026-11-28, evening)

"My ideal bot is something that makes a LOT of trades per day, very high volume, and still profits a lot, the
most amount we can, everyday." The Bollinger Band rule and channels "were just ideas". "Do lots more research
and only if needed and if it's helpful, create multiple bots that fight it out to create the best one,
multiple trades per day and profit and everything."

## What the reading says

Three notes were written that evening, each from sources opened that day (mostly abstract pages; each note
says which): `research/papers/2026-11-28-who-profits-from-trading-often.md`,
`research/papers/2026-11-28-intraday-rules-that-trade-often.md` and
`research/papers/2026-11-28-minute-data-sources.md`.

**Who profits from very many trades a day.**
- The firms that do it earn about the bid-ask spread per trade and win about half their trades. Virtu's 2014
  IPO filing reported one losing day in 1,238; press reports put it at about 5.3 million trades a day, 49% of
  them profitable.
- Their edge is speed, co-location and earning the spread instead of paying it. The races they win last 5 to
  10 millionths of a second, and six firms win over 80% of them (Aquilina, Budish and O'Neill 2022).
- Individuals: in Taiwan (1992 to 2006) fewer than 1% of day traders reliably earned money after fees; in
  Brazil (2013 to 2015) 97% of those who day-traded for 300 days or more lost money; at one US day-trading
  firm (1998 to 1999) 35.8% of 324 traders were profitable after commissions.

**What a trade costs a small account in the most liquid fund.** SPY's quoted spread is about 0.2 basis points
(one cent), and a sale pays an SEC fee of about 0.2 basis points. So one round trip in SPY costs about 0.4
basis points before any slippage. Measured retail round trips in ordinary stocks cost 7 to 46 basis points.
(A basis point is one hundredth of one percent.)

**What that does to a bot that trades often.** Trading the whole account N times a day costs
N x 252 x (cost per round trip) a year, whatever the rule is:

| Round trips a day | At 0.5 bp a round trip | At 1 bp a round trip |
|---|---|---|
| 1 | 1.3% a year | 2.5% a year |
| 5 | 6.3% | 12.6% |
| 10 | 12.6% | 25.2% |
| 20 | 25.2% | 50.4% |
| 100 | 126% | 252% |

**What intraday rules have earned.** At horizons of 1 to 60 minutes the published gross edge in index funds
is about 0.1 to 2 basis points a trade: the same size as the cost. The best-known day-trading papers assumed
costs at or near zero. Independent re-tests find SPY intraday momentum breaks even at about 2 basis points a
trade, a VWAP rule with about 17 orders a day breaks even below 1 basis point a round trip, and the plain
opening-range breakout on SPY earned 1.0% a year after costs over 2008 to 2025. No rule that trades several
times a day in SPY, QQQ or index futures has independent evidence of staying profitable after realistic costs.

**Picking the best of many bots.** Rules found by genetic search earned nothing after costs out of sample
(Allen and Karjalainen 1999). Backtest results of 888 crowd-built algorithms explained 1 to 2% of how they
did afterwards (Wiecki et al. 2016), and the fund built from the best of them closed in 2020. In a 2022 to
2023 investing contest the top scores were within what random portfolios produce.

**Data.** Alpaca's free plan gives one-minute bars for all US exchanges "since 2016" (about 11 years) when
the request ends at least 15 minutes in the past, and real-time prices from one exchange (IEX, about 2.5% of
volume). A paper-only account needs an email address. The $25,000 pattern-day-trader rule ended on
2026-06-04.

## What that means

- A bot that makes very many trades a day and profits every day is a description of a market-making firm
  with its machines inside the exchange. It cannot be built on a laptop that decides once a minute and pays
  the spread, and the lab will not pretend otherwise.
- More trades is not a goal. Every extra trade raises the bar the rule has to clear (the table above).
- What can be tested honestly: rules that trade a few times a day in very liquid funds, where the cost per
  trade is smallest. The realistic outcome, from the reading, is that most fail and a survivor is modest.
- Rules that trade often do have one real advantage: they produce many trades quickly, so a forward test on
  new prices can tell luck from skill in weeks instead of years. That is where "bots that fight it out"
  belongs.

## The plan

**Step 0 (the owner). Minute data.** Open a paper-only Alpaca account with an email, create paper API keys,
and store them with `ops/set-secret.sh ALPACA_PAPER_KEY_ID` and `ops/set-secret.sh ALPACA_PAPER_SECRET_KEY`.
Keys never pass through Claude.

**Step 1. Minute-data layer.** Download one-minute bars from 2016 for the lab's 21 funds, all-exchange feed,
raw prices, with provenance. Check them against the daily bars the lab already has (each day's open, high,
low, close and volume rebuilt from minutes), and record what the free plan really returns. About 1 GB.

**Step 2. Intraday test engine.** Decide on the bars up to a minute's close; fill at the next minute's open
plus cost. A cost model per fund built from the measured spread, the SEC fee and a slippage allowance, with
every result also shown at double cost. The same look-ahead scramble test, coin-flip twins and trial counting
as the daily engine. Positions flat by the close unless a card says otherwise.

**Step 3. First intraday batch.** At most six cards a week, written before any run. Candidates from the
reading, to be chosen then: the two cards already parked (H015 first half-hour into the last half-hour; H014
end-of-day reversal, which also needs single-stock data), a VWAP rule (the owner's idea), an opening-range
rule, and short-horizon reversal at 15 minutes. Each states how many trades a day it expects and what cost
it can survive.

**Step 4. The arena.** A separate paper book, apart from the main bot list. Every intraday card that passes
the look-ahead test enters with fixed rules and a small equal stake of pretend money, next to coin-flip bots
that trade as often and hold as long. It runs during market hours on live prices.
- Judged only on prices that arrive after a bot enters. Never on a backtest.
- Nothing is tuned during a fight. A changed bot is a new bot with a new card, and its record starts again.
- A verdict needs a pre-set number of trades (proposed: at least 300 and at least 20 sessions). A bot wins
  only if it beats its own coin-flip twins after costs, with the correction for how many bots are in the ring.
- Winners then have to repeat it on a second, untouched stretch before anything is called an edge.
- Alpaca's paper fills are known to be generous (no fees, no slippage), so the lab's own simulator with its
  own costs stays the book of record.

**Step 5. Reports.** A daily arena table in the report and in Discord: each bot, its trades, its result
after costs, and where it stands against its twins.

## Decisions that need the owner's yes

1. **The history gate for intraday ideas.** Gate G1 asks for ten years of pre-lockbox history. Free minute
   data starts in 2016, which leaves six years before the lockbox (2016 to 2021). No intraday card can pass
   G1 as written. Options: an intraday version of G1 (fewer years, many more trades, plus a required arena
   result), or buying longer history (one vendor lists one-minute data since 2004 at $29.99 a month). A gate
   change needs a note in the research log and a fresh noise test.
2. **The arena itself.** The constitution says nothing is promoted to fill a gap. An arena of unproven bots
   trading pretend money is a new stage and has to be written into the rules.
3. **The Mac during market hours.** The arena needs the Mac awake from 06:30 to 13:00 Pacific on trading
   days. Missed minutes are skipped for a bot and for its coin-flip twins alike, so the comparison stays
   fair, but there is less of it.
4. **Spending.** None is needed. Real-time prices from all exchanges would cost $99 a month and are not
   required for a paper test.

## What will not be done

- No contest on past prices to crown a "best" bot.
- No tuning on arena results, and no bringing back a rejected rule with a filter.
- No real money, and no claim that a rule works before it has beaten its coin-flip twins on new prices.
