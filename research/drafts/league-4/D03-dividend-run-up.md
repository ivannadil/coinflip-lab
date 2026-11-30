---
id: D03
title: Buy a quarterly dividend payer in the closing auction five sessions before its ex-dividend date, and sell it at the close of the last session before that date
family: dividend_demand
status: DRAFT
novelty: decay remainder
engine: stocks
strategy: dividend_run_up
params:
  bar_minutes: 30
  lead_sessions: 5
  exit_at: last_cum_close
  cycle_min_sessions: 50
  cycle_max_sessions: 75
  max_positions: 20
  high_yield_only: false
'null': stock_swap
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2012-01-01'
neighbors:
- label: hold through the ex-dividend date, sold at its close
  params:
    exit_at: ex_close
- label: only payers whose trailing yield is at or above that session's median among top-200 payers
  params:
    high_yield_only: true
sources:
- Hartzmark & Solomon (2013), JFE 109(3) (abstract; CXO summary of the 2011 draft, secondary)
- Chen & Zimmermann, Open Source Cross-Sectional Asset Pricing signal list, DivSeason (CSV read)
- Kreidl & Scholz (2021), Journal of Asset Management 22(4) (abstract)
- Hameed, Xie & Zhong (2024), University of Macau FBA working paper 202405 (abstract)
- Hartzmark & Solomon (2019), JF 74(5) (abstract)
- Harris, Hartzmark & Solomon (2015), JFE 116(3) (abstract)
- Andres & Hofbaur (2017), Journal of Corporate Finance 43 (abstract)
- Henry & Koski (2017), JF 72(1) (CXO summary of the 2014 draft, secondary; for the first neighbour)
- Ta (2015), Review of Business and Economics Studies 3(2) (abstract; evidence against, Japan)
---

## Why this draft exists
The dividend-month premium (Hartzmark and Solomon 2013) is the dated flow with the longest record in the notes (the
"dated demand" note, rank 1). Prices of dividend payers rise in the weeks before they go ex-dividend and partly
reverse afterwards. The lab's data date every ex-dividend day exactly and let a rule read it five sessions ahead
(`known["exdate"]`). The top 200 have roughly 600 such days a year, so the rule acts on most sessions.

## Originality
**What remains of a published effect after decay.**
- In US data the effect is peer-reviewed for 1927-2011: a long-short t-statistic of 16.2 (the Chen-Zimmermann list:
  0.36% a month, equal-weighted).
- It is replicated in Germany (including after publication, per a snippet) and in a 44-market working paper to 2018.
- It is absent in Japan (1991-2014).
- It is untested in US data after 2011, and in the largest stocks.

The test here is the run-up over the five sessions before a known ex-date, in the top 200, since 2016, against random
stocks.

Graveyard: no rejected card uses ex-dates. Slate 2's S12 (SPY on the days the most dividends are paid; AWAITING_DATA,
never run) is a different flow: reinvestment of paid cash, market-wide, on pay dates.

## Mechanism
- **Who wants to trade.** Investors who treat dividends as free income buy before the ex-date ("The Dividend
  Disconnect", Hartzmark and Solomon 2019). Some mutual funds buy just before payouts to inflate the dividends they
  report: in 7.4% of fund-years, funds paid out more than twice what their holdings imply (Harris, Hartzmark and
  Solomon 2015).
- **Why the demand is predictable.** Firms keep their dividend calendars; about 60% of dividend increases are
  announced in four-quarter cycles (Andres and Hofbaur 2017). So the demand arrives on dates known in advance, and it
  carries no news about value.
- **Who is on the other side.** Holders and arbitrageurs who sell into the demand. Prices rise before the ex-day and
  reverse after it (Hartzmark and Solomon 2013, abstract; Hameed, Xie and Zhong 2024: the premium partly reverses the
  next month).
- **Why it persists:**
  - the demand is not about value or taxes (Hameed et al.: it does not vary with dividend tax rates);
  - it recurs every quarter;
  - it is spread over hundreds of small dated events, each too small to interest a large arbitrageur.

## Prediction
When a top-200 stock that pays quarterly is five sessions from an ex-dividend date, buying it in the closing auction
and selling it at the close of the last session before the ex-date earns more than random top-200 stocks of the same
volatility quintile bought and sold at the same closes. Net of costs, the rule's mean daily excess return is positive
with t ≥ 2.0, and it beats its stock-swap twin (p ≤ 0.05).

## Rules
Fields are those of `research/CONVENTIONS-STOCKS.md` version 1.1, as built (`ENGINE-NOTES.md` in this folder).

### Terms
- Session d; L(d) = n_bars[d] − 2 (= `close_bars()[d] − 1`). **P(d,k)** is the last trade in bars 0 to L(d), at or
  before 15:30; undefined if there is none.
- **dividend[j,k]** (cash per share held at the close of j−1; 0 when none) and **split[j,k]** (new shares per old
  share; 1 when none): panel fields, known on session j and after.
- **known["exdate"][j,k]** is 1 when session j has a dividend, a split or a spin-off. A rule may read it from session
  j−5 on.
- **j\*(d,k)**: the latest session j ≤ d with dividend[j,k] > 0. Undefined if there is none in the panel.
- **Trailing yield:** Y(d,k) = 4 × dividend[j*,k] / (P(d,k) × Π over j* < j ≤ d of split[j,k]). That is the last
  dividend restated per today's share, four times a year, over the 15:30 price.
- Sessions are counted in the panel's own calendar: d+5 is the fifth session after d.

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Exits:** every held key whose exit session is d is sold in the closing auction of d.
2. **Candidates:** keys that meet all of these:
   - U[d,k] = 1, not held, and P(d,k) finite;
   - session d+5 exists in the panel;
   - known["exdate"][d+5,k] = 1, and known["exdate"][j,k] = 0 for j = d+1 … d+4;
   - j*(d,k) is defined, with 50 ≤ (d+5) − j* ≤ 75, counted in sessions.

   The last condition is the **quarterly-cycle test**: an event that comes about one quarter after the previous
   dividend is taken to be the next dividend, not a split or a spin-off (see "Why it may fail").
3. **Places:** at most 20 keys are held. If there are more candidates than free places, take them by Y(d,k), highest
   first (ties: key name, ascending).
4. **Buy** each chosen candidate in the closing auction of d at 1/20 of capital, with exit session d+4: the last
   session before the ex-date. N[d,k] = 1/20 while held, and W[j, b, k] = N[j−1, k] for every bar of the sessions in
   between. Weights change only at closes.

### Which returns are earned
A key bought at the close of d earns the close-to-close total returns of sessions d+1 to d+4: four nights and four
sessions before the ex-date. The ex-date's night, which carries the dividend and the price drop, is **not** held in
the baseline.

### Corporate actions, early closes, halts and the universe
- The event itself is a corporate action, and the hold ends before it. A split, spin-off or second dividend flagged
  inside the hold (d+1 to d+4) excludes the event (step 2).
- **Early-close sessions:** decision at 12:45; trades at the 13:00 close.
- **Universe:** a candidate needs U[d,k] = 1. A held key that leaves the top 200 is held to its exit; if it then has
  no bars (a year outside its download plan), the engine fills it at the official close (engine notes P2).
- **Halts:** the rule does not test for them. If the exit session has no daily bar, the engine keeps the weight until
  the first transition it can fill (engine notes E1), which can carry the position over the ex-date. A key that stops
  trading is ended by the engine (section 4; E3).
- **Missing data:** a key with a missing input is not a candidate. Nothing is filled in.

### Ties
No price is compared with a level from another day. Ranking ties go to the key name.

### Position size
1/20 per key, at most 20 keys, never more than 1 in total. When fewer than 20 events are open, the rest is cash.

## Neighbours (each differs in kind; declared before any run)
1. **Hold through the ex-date** (`exit_at: ex_close`): exit session d+5, the ex-date itself. This adds the ex-date's
   night and session. On that night `night` credits the dividend, so the holder keeps whatever part of the dividend
   the price drop does not take.
   - Henry and Koski (2017, via CXO's summary of the 2014 draft): the cum-close to ex-close return was 10 bp
     market-adjusted in 1999-2007, and 6 bp after the 2003 tax cut.
   - Hartzmark and Solomon: the reversal starts after the ex-day.
   - Which of the two dominates is the question.
2. **Higher-yield half** (`high_yield_only: true`): a candidate also needs Y(d,k) at or above the median Y over all
   keys with U[d,k] = 1, P(d,k) finite and a j* within the last 252 sessions, on session d. The premium is larger in
   higher-yield stocks (Hartzmark and Solomon 2013, via CXO). This halves the trades.

## When each input is known
- known["exdate"][d+5]: readable at d (the five-session read-ahead in section 2).
- dividend[j] and split[j] for j ≤ d: on their own sessions.
- P(d,k): at 15:30.
- U[d,k]: on session d.

Orders go to the closing auction of d.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"`, deciding. It asks the owner's question: is a payer five sessions from its
ex-date a better buy than a random stock of the same jumpiness?

Also reported, not deciding: a **custom payer twin**. Each trade is moved to a random key that meets all of these:
- U = 1 at entry and the same volatility quintile;
- paid a dividend in the 252 sessions before entry;
- known["exdate"] = 0 on every session from entry+1 to exit+1 (all readable at entry);
- not held by that twin over the span.

It asks Hartzmark and Solomon's question: is it the coming ex-date, or just being a dividend payer? In growth-led
years the two answers can differ.

## Baseline parameters and why
- **Five sessions ahead:** the furthest the lab may read an ex-date. Entering earlier would need a prediction from
  past dates or the declaration date, which is not in the data.
- **Sell at the last close before the ex-date:** Hartzmark and Solomon find prices rise before the ex-day and reverse
  after it. The dividend itself is not the edge, and a taxable owner would pay tax on it. The ex-day premium is the
  first neighbour.
- **50 to 75 sessions after the previous dividend:** a quarter is about 63 sessions. The window allows for firms that
  pay on fixed calendar dates. It never cuts a quarterly payer, and it drops monthly (about 21 sessions), semi-annual
  (about 126) and irregular payers, and most split and spin-off flags. Hartzmark and Solomon predict a dividend month
  from dividends 3, 6, 9 or 12 months earlier; the three-month lag is the quarterly payer's.
- **20 places of 5%, ranked by yield:** a tenth of the universe, as in the other drafts. The premium is larger in
  higher-yield stocks.

## Expected trades, costs and feasibility
- **Start: April 2016.** The first ex-dates of January to March 2016 set the cycle.
- **Events:** about 560 to 640 a year in the top 200, if 70% to 80% pay quarterly (the note's estimate, T0). Ex-dates
  bunch in some weeks of the quarter (my knowledge, T0), when 20 places may not hold every event. About 450 to 550
  trades a year, or 1,700 to 2,100 in round 1. These come from dates alone, so the lab can count them exactly, with
  no returns, before registration.
- **Holding time:** four sessions. Exposure averages perhaps 40% to 50%, near full in the busy weeks.
- **Cost per round trip:** both sides in the closing auction, about 1.7 bp for a $100 stock with a one-cent spread, or
  about 0.4% of capital a year.
- **Gross edge per trade needed:** about 1.7 bp to break even; about 5 bp under the three-round-trip rule.
- **Published size per event:** Hartzmark and Solomon's value-weighted four-factor alpha is 0.24% a month in predicted
  months (1927-2009, CXO summary).
  - If it accrues in the days before the ex-date, as the abstract suggests, that is about 24 bp per event.
  - If it is spread evenly over the month, a four-session hold collects about 5 bp (my arithmetic).
  - So it is between about one and five times the feasibility bar, depending on where in the month the run-up sits,
    which no opened page says.

## Why it may fail
- **Untested since 2011 in the US, and in the largest stocks.** The value-weighted alpha is about 60% of the
  equal-weighted one, and the premium is larger in less liquid stocks, while the top 200 are the most liquid.
- **Japan shows none.**
- **The run-up may come earlier.** It may start at the declaration (Kreidl and Scholz: the German premium is driven by
  returns between announcement and ex-date), before the lab can see the date, so five sessions may miss most of it.
- **Payers are a kind of stock.** In growth-led years random stocks may beat payers for reasons unrelated to
  ex-dates. The payer twin (reported) separates the two.
- **The flag mixes events.** `exdate` covers dividends, splits and spin-offs. The cycle test makes a wrong event rare,
  but a split or a special dividend 50 to 75 sessions after a regular dividend would be bought by mistake.
- **Competing explanation:** many firms declare dividends together with earnings, so some holds may sit close to an
  earnings release, and the earnings-announcement premium could be part of what is measured. The lab cannot separate
  the two without earnings dates.
- **Live use needs a feed.** The backtest knows ex-dates from the daily files, after the fact, and reads them five
  sessions early because dividends are declared weeks ahead. A live bot would need declared ex-dates from a
  corporate-actions announcement feed. Whether the paper broker's data provide them was not checked (UNVERIFIED).
- **Cost sensitivity:** low (about 0.4% a year).

## t hurdle
2.0. A replication of a published, peer-reviewed single-stock effect (Hartzmark and Solomon 2013).

## Tombstone
- Paper kill rules from the bootstrap: halve at the 95th-percentile drawdown, suspend at the 99th. Review after six
  consecutive months below the median twin.
- Retire if the measured round-trip cost over 100 trades is above 1.5 times the model.
- The bot cannot run live without declared ex-dates at least five sessions ahead. If no feed supplies them, it stays
  in the backtest.

## Sources note
Every source is in `research/papers/2026-11-29-dated-demand-in-single-stocks.md` (sections 2.1 and 2.2, and the
timing table in section 1). `post_publication_from` is the first date after Hartzmark and Solomon's 1927-2011 sample.
Engine behaviour is cited from `ENGINE-NOTES.md` in this folder.
