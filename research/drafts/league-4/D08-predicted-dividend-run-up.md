---
id: D08
title: Second try for D03. Buy a quarterly dividend payer in the closing auction ten sessions before the ex-dividend date predicted from its own past ex-dates, and sell it at the close of the last session before the actual ex-date, after at most ten sessions
family: dividend_demand
status: DRAFT
second_try: true
responds_to: D03
novelty: decay remainder
engine: stocks
strategy: predicted_dividend_run_up
params:
  bar_minutes: 30
  predict_from: four_quarters_back
  year_sessions: 252
  lead_sessions: 10
  max_hold_sessions: 10
  exit_at: last_cum_close
  cycle_min_sessions: 50
  cycle_max_sessions: 75
  max_positions: 20
'null': stock_swap
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2012-01-01'
neighbors: []
sources:
- Hartzmark & Solomon (2013), JFE 109(3) (abstract; CXO summary of the 2011 draft, secondary)
- Chen & Zimmermann, Open Source Cross-Sectional Asset Pricing signal list, DivSeason (CSV read)
- Andres & Hofbaur (2017), Journal of Corporate Finance 43 (abstract)
- Kreidl & Scholz (2021), Journal of Asset Management 22(4) (abstract)
- Hameed, Xie & Zhong (2024), University of Macau FBA working paper 202405 (abstract)
- Hartzmark & Solomon (2019), JF 74(5) (abstract)
- Harris, Hartzmark & Solomon (2015), JFE 116(3) (abstract)
- Ta (2015), Review of Business and Economics Studies 3(2) (abstract; evidence against, Japan)
---

## Why this second try exists (what round 1 showed)
D03's hold was set by the data, not by the literature. The lab may read an ex-dividend date (**ex-date**: the first day a
buyer no longer receives the declared dividend) at most five sessions ahead, through `known["exdate"]`. So D03 bought
five sessions before the ex-date and held four. Its own draft named the cost of that limit before any run: "The run-up
may come earlier ... so five sessions may miss most of it" (D03, "Why it may fail"; README, "Places where the engine or
the conventions did not let a rule be written cleanly", item 3). The published premium is about the month of the
predicted dividend (Hartzmark and Solomon), not about its last four sessions.

So this second try responds to a limit D03 declared, not to a number from round 1. The lead's brief for this draft gives
no round-1 result for D03, and none is used. In round 1's signal-only count, D03 traded as estimated (2,234 entries,
about 600 in a full year, 9.5 positions on average; `SIGNAL-COUNTS.md`). That count is used below only to estimate D08's
trades.

## The one big change, and why it is one change
- **The change: the entry date.** D03 bought five sessions before the actual ex-date, read ahead. D08 buys ten sessions
  before a **predicted** ex-date, computed from the stock's own past ex-dates only: one year (252 sessions) after its
  fourth-latest dividend, which is the same quarter a year later. The exit stays D03's: the close of the last session
  before the actual ex-date, once that date can be read. A cap ends the hold after ten sessions if the dividend does not
  come when predicted.
- **What does not change:** the universe; D03's quarterly-cycle window (50 to 75 sessions, now applied to the predicted
  gap); 20 places of 5%, filled by trailing yield when there are more candidates than places; both trades in the closing
  auction; the ex-date's night not held; the twin. No yield screen and no other filter is added.
- **The predictor is part of the change, not a second one.** A predicted date needs a rule that predicts it. This one
  follows the evidence:
  - firms keep annual calendars: "Do what you did four quarters ago" (Andres and Hofbaur 2017). Nearly 60% of dividend
    increases are announced in four-quarter cycles, so investors can expect the calendar;
  - Hartzmark and Solomon's predicted months include the twelve-month lag (dividends 3, 6, 9 or 12 months earlier);
  - quarters are not equal for many payers. A calendar with ex-dates in March, June, September and late November has
    gaps of roughly 13, 13, 11 and 15 weeks (my example, T0). The previous gap can then misplace the next date by about
    two weeks, the whole length of D08's hold, while the date a year earlier repeats. The lead's brief offered the
    previous gap as an example; the four-quarters-back date is chosen for this reason, before any run.
- **Why ten sessions ahead.**
  - The brief limits holds to about ten sessions (`BRIEF.md`, "Higher volume"). Ten is the longest hold league 4 allows,
    as in D02's time exit and D01's ten-session neighbour.
  - It doubles D03's five-session lead. When the prediction is right, five of the nine sessions held are sessions D03
    could not hold, because the date could not yet be read.
  - The premium sits before the ex-day: prices rise before it and reverse after it (Hartzmark and Solomon 2013,
    abstract). In Germany most of it accrues between the announcement and the ex-date (Kreidl and Scholz 2021).
  - A full month (about 21 sessions) would match "the dividend month" more closely. But it would break the brief's limit,
    and taking about 600 events a year would need about 50 positions at once (600 × 20 / 252, my arithmetic), so the 20
    places and D03's yield ranking would choose most trades.
- **Why the cap at ten sessions.** It keeps every hold inside the brief's limit. It also stops a position whose dividend
  is late, cut or suspended from becoming a long hold of a stock with no dividend coming. A dividend one session late is
  still sold at its last close before the ex-date, because the cap's close is then that close.

## Originality
**What remains of a published effect after decay.**
- In US data the dividend-month premium is peer-reviewed for 1927-2011: a long-short t-statistic of 16.2 (the
  Chen-Zimmermann list: 0.36% a month, equal-weighted). It is replicated in Germany (including after publication, per a
  snippet) and in a 44-market working paper to 2018. It is absent in Japan (1991-2014).
- It is untested in US data after 2011, and in the largest stocks.
- D08 is closer to the published design than D03 was. The published premium is defined on months predicted from past
  dividends, which is what D08 trades on. D03 traded on the date as announced.

Graveyard: no rejected card uses ex-dates (as for D03). D08 is not a filter on D03: it moves the entry date and adds no
condition on the stock.

## Mechanism
- **Who wants to trade** (as for D03). Investors who treat dividends as free income buy before the ex-date (Hartzmark
  and Solomon 2019, "The Dividend Disconnect"). Some mutual funds buy just before payouts to raise the dividends they
  report (Harris, Hartzmark and Solomon 2015).
- **Why the demand can be dated in advance.** Firms keep their dividend calendars (Andres and Hofbaur 2017). So the
  demand arrives on dates that the stock's own history predicts, and it carries no news about value.
- **When it arrives.** Before the ex-day, with a reversal after it (Hartzmark and Solomon 2013, abstract). Hameed, Xie and
  Zhong (2024) find the premium in ex-dividend months, partly reversed the next month. A hold that ends at the last close
  before the ex-date keeps the rise and avoids the reversal.
- **Who is on the other side, and why it persists** (as for D03). Holders and arbitrageurs sell into the demand. The
  demand is not about value or taxes (Hameed et al.: it does not vary with dividend tax rates), it recurs every
  quarter, and it is spread over hundreds of small dated events, each too small to interest a large arbitrageur.
- **Round 2's state.** Demand for dividends is higher when interest rates are low and markets have done badly (Hartzmark
  and Solomon 2019), and the premium is larger after downturns (Hameed et al.). 2020-2021 had near-zero short rates and
  the 2020 crash (my knowledge, T0).

## Prediction
When a top-200 quarterly payer's next ex-dividend date, predicted from its own ex-date four quarters back, is ten
sessions away, buying it in the closing auction and selling it at the close of the last session before the actual
ex-date (after at most ten sessions) earns more than random top-200 stocks of the same volatility quintile bought and
sold at the same closes. In round 2 (2020-2021), net of costs, the rule's mean daily excess return is positive with
t ≥ 2.0, and it beats its stock-swap twin (p ≤ 0.05).

## Rules
Fields are those of `research/CONVENTIONS-STOCKS.md` version 1.2, as built (`ENGINE-NOTES.md` in this folder). Every
trade is in the closing auction, so conventions 1.3 does not change this rule's costs.

### Terms
- Session d; L(d) = n_bars[d] − 2 (= `close_bars()[d] − 1`). **P(d,k)** is the last trade in bars 0 to L(d), at or
  before 15:30; undefined if there is none.
- **dividend[j,k]** (cash per share held at the close of j−1; 0 when none) and **split[j,k]** (new shares per old share;
  1 when none): panel fields, known on session j and after.
- **known["exdate"][j,k]** is 1 when session j has a dividend, a split or a spin-off. A rule may read it from session
  j−5 on. This rule reads only j = d+1.
- Sessions are numbered and counted in the panel's own calendar, as in D03 (`RECONCILIATION.md`, G4): d+1 is the next
  session, and 252 sessions is the lab's year.
- **Dividend sessions:** D1(d,k) > D2(d,k) > D3(d,k) > D4(d,k) are the four latest sessions j ≤ d with
  dividend[j,k] > 0 (D1 the latest). Undefined if the panel has fewer than four up to d. They do not depend on U.
- **Predicted ex-date:** p(d,k) = D4(d,k) + 252, a session number: the same quarter one year after D4. It may lie beyond
  the panel's last session. The rule never reads anything at p.
- **Quarterly-cycle test:** 50 ≤ p(d,k) − D1(d,k) ≤ 75 (D03's window, applied to the predicted gap). Equivalently,
  177 ≤ D1 − D4 ≤ 202: four dividends over the last three quarters, spaced so that the next is due about a quarter after
  the last. It drops monthly payers (p − D1 near 190), semi-annual and irregular payers, and the quarters just after a
  special dividend.
- **Trailing yield** (D03's, with j* = D1): Y(d,k) = 4 × dividend[D1,k] / (P(d,k) × Π over D1 < j ≤ d of split[j,k]).

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Exits:** a held key is sold in the closing auction of d if either:
   - known["exdate"][d+1,k] = 1 (session d+1 has a dividend, a split or a spin-off, so d is the last session before
     it); or
   - d is the tenth session after the session it was bought (the cap).

   Otherwise it is held. A NaN flag does not trigger the exit; the cap still does. On the panel's last session nothing
   is sold (`RECONCILIATION.md`, G4).
2. **Candidates:** keys that meet all of these:
   - U[d,k] = 1; not held after step 1, and not sold at this close; P(d,k) finite;
   - D1 to D4 defined, and d = p(d,k) − 10: the predicted ex-date is the tenth session after d (equivalently, d is the
     242nd session after D4);
   - the quarterly-cycle test passes;
   - session d+1 exists in the panel, and known["exdate"][d+1,k] = 0 exactly. A flag tomorrow would leave no session to
     hold. A NaN flag also blocks the entry (`RECONCILIATION.md`, G6).
3. **Places:** at most 20 keys are held, counted after step 1's sales. If there are more candidates than free places,
   take them by Y(d,k), highest first (ties: key name, ascending).
4. **Buy** each chosen candidate in the closing auction of d at 1/20 of capital. N[d,k] = 1/20 while it is held, and
   W[j, b, k] = N[j−1, k] for every bar of the sessions in between. Weights change only at closes.

### Which returns are earned
A key bought at the close of session e earns the close-to-close total returns of sessions e+1 to x. Here x is the
session before the first flagged session after e, or e + 10, whichever comes first.
- Dividend on the predicted session (e + 10): x = e + 9, nine nights and nine sessions. The ex-date's night, which
  carries the dividend and the price drop, is not held.
- One session late: x = e + 10, which is again the last close before it.
- Later, or no dividend at all: x = e + 10, before any ex-date.
- Earlier: x is the session before it.

### Corporate actions, early closes, halts and the universe
- **The hold ends before any flagged event** (a dividend, a split or a spin-off), because the flag cannot tell them
  apart. A split or spin-off inside the window ends the trade early; in D03 it excluded the event. The prediction itself
  uses only past `dividend` fields, never the flag.
- **Early-close sessions:** decision at 12:45; trades at the 13:00 close.
- **Universe:** a candidate needs U[d,k] = 1. A held key that leaves the top 200 is held to its exit. If it then has no
  bars (a year outside its download plan), the engine fills it at the official close (engine notes P2).
- **Halts:** the rule does not test for them. If the exit session has no daily bar, the engine keeps the weight until the
  first transition it can fill (engine notes E1), which can carry the position over the ex-date; `night` then credits
  the dividend. A key that stops trading is ended by the engine (section 4; E3).
- **Missing data:** a key with a missing input is not a candidate. Nothing is filled in.

### Ties
No price is compared with a level from another day. Ranking ties go to the key name, ascending.

### Position size
1/20 per key, at most 20 keys, never more than 1 in total. When fewer than 20 positions are open, the rest is cash.

## Neighbours
None. A second try is one run (`APPROVED.md`).

## When each input is known
- dividend[j,k] and split[j,k] for j ≤ d, and so D1 to D4, p(d,k) and the cycle test: on their own sessions. The
  prediction uses only the stock's own past ex-dates.
- known["exdate"][d+1,k]: readable at d (the read-ahead allows five sessions; the rule uses one).
- P(d,k): at 15:30.
- U[d,k]: on session d.

Everything is known at the 15:45 decision. Orders go to the closing auction of d.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"`, deciding. It asks the owner's question: is a payer ten sessions from its
predicted ex-date a better buy than a random stock of the same jumpiness, held over the same closes?

D03's draft also described a custom payer twin (a random payer with no ex-date in the span), to ask whether the edge is
the coming ex-date or just being a payer. It was not built for round 1 (`APPROVED.md`), and it is not asked for here.
The deciding twin cannot separate the two (see "Why it may fail"). Reported, not deciding: the unmatched twin, and the
beta and alpha against SPY.

## Baseline parameters and why
- **Predicted from four quarters back, 252 sessions:** the firm's own annual calendar (Andres and Hofbaur; Hartzmark and
  Solomon's twelve-month lag); 252 sessions is the lab's year. A calendar year has a session or two more or fewer than
  252, so the predicted date can be off by a session or two. The exit uses the actual date, so that error only moves the
  entry.
- **Ten sessions ahead, at most ten held:** the brief's longest hold, twice D03's lead, and inside the predicted month
  (above).
- **Sell at the last close before the actual ex-date:** D03's exit. Prices rise before the ex-day and reverse after it;
  the dividend itself is not the edge; the ex-day premium was D03's first neighbour.
- **50 to 75 sessions:** D03's quarterly window, applied to the predicted gap.
- **20 places of 5%, ranked by trailing yield when full:** D03's. Because D08 holds about twice as long, the places
  fill more often than in D03 (below).

## Expected trades in round 2, costs and feasibility
- **Panel:** round 2's, built with `history_from` = 2016-01-04 as in round 1, so every regular payer has four dividends
  before 2020-01-02. Entries start in the first weeks of 2020.
- **Events:** D03 made 587 to 604 entries in each full year of round 1's count (`SIGNAL-COUNTS.md`). D08's predicted
  events should be about as many: the same quarterly payers, one prediction a quarter.
- **Places:** each D08 trade lasts about nine sessions instead of four. Taking every event would need about
  600 × 9 / 252 ≈ 21 positions on average, and more in the weeks when ex-dates bunch (my arithmetic). So the 20 places
  will be full in busy weeks, and D03's yield ranking will then choose the higher yields.
- **Trades:** about 70% to 85% of events, about 400 to 500 a year, or about 800 to 1,000 in round 2 (my estimate, T0).
  That is far above 300. A count from dates alone on round 1's panel (no returns) would settle it before the run.
- **Holding time:** nine sessions when the prediction is right, at most ten. Exposure is near full in busy weeks.
- **Cost per round trip:** both sides in the closing auction, about 1.7 bp for a $100 stock with a one-cent spread
  (1.2 bp at $200, 2.7 bp at $50). That is about 0.4% of capital a year (450 × 1.7 bp / 20).
- **Gross edge per trade needed:** about 1.7 bp to break even; about 5 bp under the lab's three-round-trip rule.
- **Published size per event:** Hartzmark and Solomon's value-weighted four-factor alpha is 0.24% a month in predicted
  months (1927-2009, CXO summary).
  - Spread evenly over the month's 21 sessions, a nine-session hold collects about 10 bp (my arithmetic).
  - If it accrues in the days before the ex-date, as the abstract suggests, up to about 24 bp.
  - Both are two to five times the feasibility bar. The size in the largest stocks since 2016 is unknown.

## Why it may fail
- **Untested since 2011 in the US, and in the largest stocks.** The value-weighted alpha is about 60% of the
  equal-weighted one, and the premium is larger in less liquid stocks, while the top 200 are the most liquid. Japan
  shows none.
- **Payers are a kind of stock.** In growth-led stretches random stocks beat payers for reasons unrelated to ex-dates,
  and 2020 was one (my knowledge, T0). The volatility match removes only part of that, and the payer twin is not built.
- **Predictions fail.** Calendars move, special dividends break the four-quarter count, and some payers cut or suspended
  their dividends in 2020 (my knowledge, T0). A failed prediction buys a payer with no dividend coming and holds it ten
  sessions: a random payer, which the twin then judges.
- **The places bind.** In busy weeks D03's yield ranking decides which events are held, so in those weeks the rule acts
  partly as a selection of higher yields. It is D03's rule, not a new screen, but it acts more often here.
- **The run-up may start earlier still,** at the declaration, which for some payers comes several weeks ahead (my
  knowledge, T0; the lab has no declaration dates). Ten sessions may still miss part of it.
- **Earnings.** Many firms declare dividends with their earnings, so a ten-session hold contains an earnings release
  more often than D03's four sessions did. The earnings-announcement premium may then be part of what is measured, and
  the lab cannot separate the two without earnings dates.
- **Live use needs a feed.** A live bot needs each stock's past ex-dates (its own history) and tomorrow's declared
  ex-date by 15:45, for the exit and the entry check. Whether the paper broker's data provide declared ex-dates was not
  checked (UNVERIFIED).
- **Cost sensitivity:** low (about 0.4% a year).

## t hurdle
2.0. A replication of a published, peer-reviewed single-stock effect (Hartzmark and Solomon 2013), on predicted dividend
dates, as the paper defines its event.

## Tombstone
- Paper kill rules from the bootstrap: halve at the 95th-percentile drawdown, suspend at the 99th. Review after six
  consecutive months below the median twin.
- Retire if the measured round-trip cost over 100 trades is above 1.5 times the model.
- Retire if, over a calendar year, fewer than two-thirds of the trades are sold at the last close before an actual
  ex-dividend date (the predictions no longer match the firms' calendars).
- The bot cannot run live without each stock's declared ex-date at least one session ahead. If no feed supplies it, the
  bot stays in the backtest.
- **This is D03's one second try.** If D08 fails any of round 2's conditions (the look-ahead test, money after costs, its
  matched twins at p 0.05 or less, at least 300 trades), or, as a champion, round 2's field-wide luck test, the dividend
  run-up ends in league 4: no third try.

## Sources note
Every source is in `research/papers/2026-11-29-dated-demand-in-single-stocks.md` (sections 2.1 and 2.2, and the timing
table in section 1). Hartzmark and Solomon's twelve-month lag is also in `2026-11-29-scheduled-flows.md` (F1).
`post_publication_from` is the first date after Hartzmark and Solomon's 1927-2011 sample, as for D03. D03's design limit
is cited from D03 and this folder's README. Round-1 counts are from `SIGNAL-COUNTS.md`. Engine behaviour is cited from
`ENGINE-NOTES.md` and `RECONCILIATION.md` in this folder.
