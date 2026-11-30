# League 4: draft slate of stock rules (PAPER, not registered)

Drafted 2026-11-29 by the mechanism analyst, from `BRIEF.md` and `APPROVED.md` in this folder. These are **drafts**,
not hypothesis cards: nothing here is registered, coded or run. All money is pretend money. Every draft is long-only
and unlevered, trades the monthly top 200 under `research/CONVENTIONS-STOCKS.md` version 1.1 as the engine builds it
(`ENGINE-NOTES.md` in this folder), and sizes positions at 1/k of capital each, with at most k positions.

**What was and was not read.**
- Read:
  - `CLAUDE.md`; this folder's `APPROVED.md` and `BRIEF.md`;
  - `research/CONVENTIONS-STOCKS.md` 1.1 in full, and `CONVENTIONS-INTRADAY.md` sections 2, 3 and 9;
  - `ENGINE-NOTES.md`, which the engine's builder wrote in this folder while the drafts were being written; the
    drafts were checked against it;
  - the five 2026-11-29 notes in full, plus passages of four older notes found by search (the 2026-11-28 scanning,
    conditional-reversal, universe-and-costs and fair-contests notes);
  - slate 3's README and T01; league 1's README and L09; `docs/STOCK-SCANNER-PLAN.md`; `docs/MASTER-PROMPT.md`
    sections 6 and 7; `STRATEGY_REGISTRY.md`; the front matter of cards H014 and H017 to H036;
  - for field names and gate contracts only: `qlab/stocks/panel.py`, `qlab/data/stocks.py` (the daily start date),
    `qlab/research/gates.py` (G7, G9) and `qlab/research/cards.py` (twin kinds).
- Not opened:
  - anything in `research/reports/` or `research/audits/`;
  - anything under `data/`, including the measured spread table, so every opening-auction cost below is an
    assumption;
  - any price file, `RESEARCH_LOG.md` or `PROJECT_STATUS.md`.
- Results seen anyway: the brief says only the two month-end bots survive, and slate 3's README quotes three fund
  results (H023, H021, L08). No stock result exists, and no setting below was chosen from a result.

## The slate, ranked by evidence

The trade counts are my estimates from published signal frequencies and the calendar, not counts.
- **Cost per round trip** is the convention's `max(0.15, half_spread) + 0.35` bp a side, for a $100 stock with a
  one-cent spread: 1.7 bp in the closing auction (1.2 bp at $200, 2.7 bp at $50). Opening-auction sides are charged
  the measured `open` half-spread, assumed here to be two to three times the rest-of-day one.
- **Gross edge needed** is the break-even (one round trip), then the lab's feasibility rule (three round trips;
  `docs/MASTER-PROMPT.md` section 6, step 7).
- **Published size** is the long leg over the average stock, my arithmetic from the notes (long-short spreads halved),
  with each source's sample.

| Rank | Id | Rule in one line | Family | Evidence: verdict, tier | Holding time | Trades a year in round 1 (first trade) | Cost per round trip | Gross edge needed: break-even / three round trips | Published size per trade | Twin | t |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | D01 | Each session buy the four stocks with the lowest five-session return net of beta times their sector fund; hold five sessions; 20 positions | liquidity_provision | ALIVE in the residual form (plain form WEAKENED); T1 | 5 sessions | ~900-1,000; ~3,300-3,700 in all (May 2016) | ~1.7 bp | 1.7 / ~5 bp | ~14-30 bp (1963-2009 samples) | `stock_swap`, volatility quintile | 2.0 |
| 2 | D02 | Above the 200-session average with a two-session RSI of 5 or less: buy at the close; sell on a close above the five-session average or after ten sessions | liquidity_provision | WEAKENED; T1, practitioner only | ~4-5 sessions, at most 10 | ~500-900; ~1,600-2,900 (mid-Oct 2016) | ~1.7 bp | 1.7 / ~5 bp | 33-90 bp gross; ~10-65 bp over a random stock (2004-2026 tests) | `stock_swap` | 3.0 |
| 3 | D03 | Buy a quarterly payer at the close five sessions before its ex-dividend date; sell at the last close before it | dividend_demand | ALIVE in sample (1927-2011), untested in the US since; T1 | 4 sessions | ~450-550; ~1,700-2,100 (Apr 2016) | ~1.7 bp | 1.7 / ~5 bp | ~5-24 bp, depending on where in the month the run-up sits (1927-2009) | `stock_swap` (payer twin reported) | 2.0 |
| 4 | D04 | Each night hold the 20 stocks with the highest mean night return over 21 nights, closing auction to opening auction | night_day_clientele | WEAKENED; T1 | one night | ~5,000; ~18,500 (Apr 2016) | ~2.5 bp (2-4; 1.7 if the open costs no more than the close) | 2.5 / ~7.5 bp | 3.6-13 bp in sample (1992-2014); at most ~1-2 bp after 2014 (one practitioner test) | `stock_swap` | 2.0 |
| 5 | D05 | **New idea.** D01 with the residual measured over trading hours only (open to close; the nights left out) | liquidity_provision | New: a combination of two T1 results, T0 as a whole | 5 sessions | ~900-1,000; ~3,300-3,700 (May 2016) | ~1.7 bp | 1.7 / ~5 bp | none published; ~8-15 bp by analogy (T0) | `stock_swap` | 3.0 |

Every entrant clears the history rule (300 trades over rounds 1 and 2) many times over. D01, D04 and D05 trade at
every close; D02 and D03 on most sessions.

**Neighbours, declared on each draft; all differ in kind:**
- **D01:** plain (raw) reversal; a ten-session hold; picks only after a VIX close above its one-year median; losers
  only in the four strongest sectors.
- **D02:** no trend filter; every trade in the opening auction, with signals from the true close; a close in the
  bottom quarter of the day's range.
- **D03:** hold through the ex-date; the higher-yield half only.
- **D04:** a one-year window; a one-week window.
- **D05:** raw trading-hours return; today's session only; a ten-session hold.

## Why these five and not others
These are the families where the notes agree the effect is still there in large stocks, and where its published size
per trade clears the lab's three-round-trip rule at the lab's costs, ordered by that evidence:
- **D01, residual reversal:** the one family two scouts rate ALIVE, with independent replications in large stocks,
  after publication and long-only.
- **D02, the two-session RSI pullback:** the only practitioner rule with positive point-in-time large-stock tests
  after 2016.
- **D03, the dividend run-up:** the dated flow with the longest peer-reviewed record (t = 16), on an event the lab can
  date exactly.
- **D04, night persistence:** the strongest single-stock persistence result in sample, and the only way to use the
  night-and-day evidence. It reaches the three-round-trip bar only on in-sample numbers. It is kept, labelled as the
  weakest, because it is the slate's one bet on a different payer (buyers in the opening auction) rather than on
  liquidity provision.
- **D05, the new idea:** applies the night-and-day evidence to the best family, so the slate's one unproven entrant
  rests on the strongest base.

The end-of-day reversal, the day half of the night-and-day family, same-weekday momentum and the half-hour versions
were left out, because their published size in the most traded names is at or below one to three round trips. Every
idea that needs earnings dates, turnover, options or holdings is listed under "needs data". The slate stops at five
on purpose: each extra entrant raises the luck bar every other entrant must clear, and no remaining candidate has the
evidence to pay for that.

## Candidates rejected, and why

| Candidate | Notes' verdict | Why it was not drafted |
|---|---|---|
| End-of-day reversal (buy the day's losers at 15:30, sell at the close) | WEAKENED in the most traded names | It is already card H014 (AWAITING_DATA, no rules yet). In the full S&P 500 it is 0.74 bp a day long-short in 2023-2026, and the weakness sits in the very largest names (Vidovich and Zerjal 2026), which are this universe. That leaves about 0.4 to 1.6 bp per trade on the long leg against a 1.7 bp round trip. If the lead wants it run, H014 needs its rules written; it is not a new draft |
| Intraday winners held by day (the day half of night and day) | ALIVE in sample, untested after 2013 | About 3 to 5 bp a day on the long leg against an open-plus-close round trip of 2 to 4 bp: below three round trips. As a D04 neighbour it would also put G7 at risk |
| A sharp 30-minute fall the sector did not share, held 30 to 60 minutes (the plan's first idea, L09 on stocks) | Half-hour reversal in large stocks: alive before costs, dead after (11-28 notes) | Its mechanism is kept as D05: the trading-hours fall, held five sessions, the horizon of inventory pressure |
| Same-weekday momentum (Da and Zhang 2024) | ALIVE gross; one working paper | About 4.9 bp per one-day trade on the long leg (all stocks, gross, halving), against a 5.1 bp three-round-trip bar. No large-stock result; rounds 1 and 2 lie inside its sample; seasonality replicates poorly (Jensen, Kelly and Pedersen) |
| Plain weekly reversal | WEAKENED; the UTRN fund closed | Kept as D01's first neighbour |
| Pairs (buy the laggard of a close partner) | WEAKENED | Long-only, it is D01 with a one-stock peer group ("peers" note, topic 3). A peer yardstick could be a later second try |
| Short-term momentum in high-turnover stocks (Medhat and Schmeling) | ALIVE in sample, CONTESTED out of sample | A one-month hold (beyond ten sessions), and it needs shares outstanding: needs data |
| Month-end cash selling of losers (Nathan, Suominen and Tasa) | ALIVE in sample (working paper) | The documented leg is the losers' fall, a short side. The long side is not sized, and the sector form (H009) was rejected |
| Option-expiration selling in high-volatility or deep-in-the-money-call stocks | CONTESTED | Never re-tested; its strongest form needs open interest; OPEX week on SPY (H010) was rejected |
| S&P 500 additions and deletions | WEAKENED | Few events inside the top 200, and the announcement dates are unknown |
| The ex-day premium alone (one-night dividend capture) | WEAKENED (6 bp after 2003; nothing measured after 2007) | Tested inside D03 as its first neighbour |
| Quarterly index share changes; quarter-end pumping; December tax-loss selling; splits | Under 1 bp; DEAD since 2011; small-cap; a handful of events | Too small, gone, or too few |
| Volume shock today, return overnight (Cartea et al. 2025) | CONTESTED; one working paper, read through CXO | About 6.7 bp a night long-short (about 3 bp on the long leg) against a night round trip of about 2.5 bp |
| Multi-day rebound after a large overnight drop (Bahcivan et al.) | CONTESTED | One working paper, with no size split and no costs. Night moves are mostly news, which is D05's premise |
| First break of a 52-week high, held for days | CONTESTED | Old, small-firm evidence; no test since 2016 at this horizon |
| Buying gaps down (Chan); narrow-range and inside days (Crabel); trend templates; *Street Smarts* patterns | DEAD; CONTESTED; DEAD; CONTESTED | Dead by the author's own account, or no single-stock test with costs |
| Machine-learned daily rankings | DEAD after about 2010 | Mostly short-term reversal in volatile stocks inside a black box (Fischer and Krauss). D01 tests that mechanism directly |
| The sector fund leading the stock | DEAD at minutes, WEAKENED at days | Funds do not lead their holdings (Box et al. 2021) |
| Tug-of-war intensity (Akbas et al.) | ALIVE in the US, weak in the biggest stocks | A monthly hold, beyond ten sessions |
| Beta by night and by day | WEAKENED | Mostly the market's night premium times beta, which the matched twin shares |

## Needs data (not drafted)

| Idea | What is missing | Free source (a new source needs the owner's yes) |
|---|---|---|
| Residual reversal with earnings days removed (Dai et al.; Collin-Dufresne and Daniel) | Earnings dates | SEC EDGAR Form 8-K, Item 2.02 |
| Episodic pivots; post-earnings drift; the end of employee trading blackouts | Earnings dates and news | EDGAR 8-K Item 2.02 (dates only; no news) |
| Short-term momentum in high-turnover stocks | Shares outstanding | EDGAR XBRL filings |
| Expiration-day selling in stocks with many deep in-the-money calls (Chiang) | Option open interest | OCC or Cboe |
| Dividend pay-date reinvestment in the paying stock (Ogden) | Pay dates | A corporate-actions feed |
| S&P 400-to-500 migrations | Announcement dates and S&P 400 membership | S&P press releases |
| Ownership-conditioned versions (Aboody et al.; Cheng et al.) | Institutional holdings | SEC Form 13F |

A live (paper) D03 would also need declared ex-dates five sessions ahead from an announcement feed. The backtest has
them from the daily files. Whether the paper broker's data provide them was not checked.

## Correlated groups
1. **D01 and D05.** They share all their machinery; D05's signal is D01's with the nights removed, so many picks will
   be shared. Read them together: D05 beating its twin by more per trade than D01 does is the new idea's real test.
2. **D01, D02 and D05.** All three buy recent losers for about a week. D02's raw two-day falls overlap the other two
   most on market-wide down days. D01 and D05 remove the sector's move, so they overlap less on those days.
3. **D04 and D05.** Stocks that fell by day tend to rise at night (Lou, Polk and Skouras's cross-half reversal), so
   D05's picks may overlap D04's. They hold different segments: D04 holds nights only.
4. **D03** stands mostly apart: dividend payers, calmer stocks, fixed dates.

A rough reading: five drafts make three or four independent bets.

## Runs, and the bar a winner must clear
- **Trials if the whole slate is run:** 5 baselines + 14 neighbours = **19** (D01 has 4 neighbours, D02 3, D03 2, D04
  2, D05 3). Any second try after round 1 adds more.
- **Luck bar.** This uses the fair-contests note's formula (item 5), my arithmetic.
  - For N = 19, E_N ≈ 0.4228 × 1.62 + 0.5772 × 2.07 ≈ 1.88.
  - The best of 19 independent no-edge rules then shows an annual Sharpe ratio of about 0.97 over round 1 (3.75
    years) and about 0.78 over rounds 1 and 2 (5.75 years).
  - D01 and D05 trade from May 2016 (about 3.7 years of round 1), so their bar is about the same. D02 trades from
    mid-October 2016 (about 3.2 years), so its round-1 bar is about 1.05.
  - Correlation within the groups above lowers the effective count.
- **G9 families (the deflated Sharpe counts every trial in a family):**
  - D01, D02 and D05 join `liquidity_provision`, with H008, H014, H017 to H020 and league 1's reversal entries if they
    are counted there. This is honest, because the mechanism is the same, but it makes G9 strict for all three.
  - D03 opens `dividend_demand`. Slate 2's S12 (`month_payment_cycle`) is a different flow.
  - D04 opens `night_day_clientele`. The lead may decide it belongs with H001, H002 and H012
    (`overnight_risk_transfer`). My reading is that the mechanism differs: choosing stocks against random stocks on
    the same nights, rather than owning the market at night. The trial count is the lead's call.
- **G2 and G7 measure the market here.** For long-only rules that are mostly invested (D01, D02, D05), the mean excess
  return over cash and every neighbour's profit are dominated by the market's drift. The evidence of an edge sits in
  G3 (the stock-swap twin) and G8 (alpha against SPY).
  - For that reason no neighbour was chosen to fail on purpose (for example D05 with the night residual): G7 would
    then fail the baseline by design. The comparison between D01 and D05 does that job across entrants.
  - I suggest the runner report each neighbour's stock-swap p-value, not deciding, since the runner gives neighbours
    no twin.
- **Second tries.** `APPROVED.md` lets "each family" come back once after round 1. D01, D02 and D05 share the label
  `liquidity_provision`. Whether that means one second try for the three or one for each draft is the lead's call.
- **The week's limit.** `CLAUDE.md` allows six new hypotheses a week. Cards H021 and H023 to H036 were registered on
  2026-11-29, and H020 and H022 on 2026-11-28. Five more is the owner's or the lead's call; these drafts do not
  assume it.

## Before any run (for the lead)
1. **Counts.** A signal-only count with no returns for each draft. D03's comes from dates alone. D02's and D04's need
   only prices up to each signal.
2. **The twin kind.** Registration needs `stock_swap` in `qlab/research/cards.py`'s `NULL_KINDS` (today: `shift`,
   `custom`, `paired_night_day`, `n/a`), or league 4's own runner path.
3. **Panel history.** Build every panel with `history_from` = 2016-01-04, so the 120-session beta, the 200-session
   average and the 252-session windows see all of 2016.
4. **Two public-page checks, with no download:**
   - D05's premise that most US companies report earnings outside trading hours;
   - D02's rules against Connors and Alvarez's book (the sources were StockCharts and CXO).
5. **D03's live dependency** on declared ex-dates (above).
6. **The calls above:** the G9 family for D04, the second-try counting, and the week's limit.
7. **Classes and ids.** New classes for all five, with ids from the next free one (H037 onward).

## Places where the engine or the conventions did not let a rule be written cleanly
1. **`stock_swap` is not yet a twin kind the card loader accepts** (item 2 above).
2. **`known["exdate"]` merges dividends, splits and spin-offs.** D03 infers a dividend from the quarterly cycle (50 to
   75 sessions after the previous one), and a split or special dividend at that distance would be bought by mistake.
   A separate read-ahead flag for dividends, which are declared weeks ahead, would remove the inference.
3. **The five-session read-ahead fixes D03's entry** at exactly five sessions before the ex-date. The literature's
   run-up may begin at the declaration, which the data cannot date.
4. **Sectors and betas.** `sector` is −1 in April 2016, because its 120-session window holds only about 60 sessions of
   2016 data and 80 are needed (engine notes P7). So D01 and D05 start in May 2016. The panel has no betas, so both
   rules compute them from `sector`'s own window and minimum.
5. **The fund `day` field.** The stock conventions say the fund `night` and `day` are "as in
   `CONVENTIONS-INTRADAY.md`", whose `day_return` is close to close. The engine uses C / O − 1 (engine notes P8, which
   flags the same ambiguity). The drafts compute the fund's open-to-close from `ref[f].O` and `ref[f].C`, so nothing
   depends on the wording, but the page should say "open to close".
6. **Opening-auction costs.** The engine charges the measured `open` half-spread on bar-0 trades, although an auction
   order does not cross the spread (night-and-day note, point 4). This is conservative, and it decides D04's
   feasibility and D02's opens neighbour. The measured value was not read for these drafts.
7. **Decision time.** With 30-minute bars a 15:45 decision reads prices to 15:30 (`close_bars()`, engine notes P14).
   With 15-minute bars it would read to 15:45, closer to the close for D02's RSI. All five drafts use 30, so one panel
   serves the slate.
8. **Halts and years without bars are left to the engine.** No draft tests for a halt. Each sets its weights, and the
   engine holds what it cannot fill (E1), counts the move across a gap (E2), and fills a key held into a year with no
   bar file at the official open and close (P2). Rules that postponed their own sales would never sell such a key.
9. **The universe is read only on its own session.** The page says U "is known in advance and may be used on any
   day", but the look-ahead test corrupts later sessions' U (engine notes L3). The drafts read U[d] on session d only,
   and D02's opens neighbour reads U[d+1] at the open of d+1.
10. **Neighbours get no twin in the runner** (as in slate 3), and for these rules G7 mostly measures the market (above).
11. **`aux["VIX"]` exists only on the panel's sessions.** D01's stress neighbour therefore takes its one-year median
    over fewer than 252 sessions until early 2017 (and needs at least 60).
12. **G1's ten years of history cannot be met** with minute data from 2016. The league's rule of 300 trades over
    rounds 1 and 2 stands in, as for leagues 1 to 3.

## Files
- `D01-sector-residual-reversal.md`
- `D02-rsi2-pullback-in-uptrend.md`
- `D03-dividend-run-up.md`
- `D04-night-winners-at-night.md`
- `D05-trading-hours-residual-fall.md` (the new idea)
- `BRIEF.md` and `APPROVED.md` (the owner's decisions and the brief), and `ENGINE-NOTES.md` (the engine's builder;
  not written by this slate)

## Lead's addendum (2026-11-29, before any code for these drafts and before any stock price was read for them)

**The two public-page checks the drafts asked for:**
- **D05's premise holds.** Almost no S&P 500 company reports earnings during market hours: a Nasdaq analysis of the
  2022-23 reporting seasons found about 56% before the open and 44% after the close
  (https://nasdaq.com/articles/earnings-announcements-sliced-and-diced); intraday releases fell from 22% in 2000 to 2%
  in 2011 (Stanford GSB, https://www.gsb.stanford.edu/index%2ephp/node/378526); and Grégoire and Martineau (2022) report
  99.1% of S&P 1500 announcements outside regular hours in 2011-2015, as cited by Christensen, Timmermann and Veliyev
  (https://arxiv.org/pdf/2601.08962, search result only). So in league 4's years earnings news lands in the nights,
  which D05 leaves out of its signal. Part of the reaction to a pre-open release continues after the open (Lyle et al.,
  Columbia working paper, search result only), which D05's "why it may fail" already names.
- **D02 matches the published rules** on StockCharts ChartSchool's RSI(2) page (opened 2026-11-29): Connors "recommends
  the 200-day moving average"; buy below 10, and "returns were higher when buying on an RSI dip below 5"; he "advocates
  the before-the-close approach" and "exiting long positions on a move above the 5-day SMA"; no stops, and the page
  gives no time stop. D02's ten-session time exit is the draft's own addition, declared here before any run.

**The lead's calls the README asked for:**
1. **Second tries are counted per draft.** Each draft is one idea, so each may return once after round 1 (at most five
   second tries), under `APPROVED.md`. D01, D02 and D05 share a mechanism label, not an idea.
2. **D04 keeps its own family**, `night_day_clientele`: it chooses stocks against random stocks on the same nights,
   which the matched twin isolates, rather than owning the market at night. League rounds use the twin, the double
   cost and the field-wide SPA test, not the daily pipeline's G9.
3. **Twins for neighbours:** the league runner gives every run, neighbours included, its stock-swap twin, so
   neighbours' p-values are reported (they cannot go through on their own).
4. **The week's limit** is answered in `APPROVED.md`.
5. **Ids:** league drafts keep their draft ids (D01 to D05) in the ledger, as leagues 1 to 3 did; they are not
   registered as H-cards unless one survives to the final.

## Second tries (after round 1)

Drafted 2026-11-29 (evening) by the mechanism analyst, after round 1 and before any 2020-2021 result exists. Paper
trading only. They follow the owner's "Yes, both" in `APPROVED.md` (its last section): at most one second try per draft,
each one new draft with one big change and the reason for it, never a filter on the old rule, written and committed
before any 2020-2021 result exists. They run in round 2 (2020-2021) only, and anything that holds up is audited before
the held-back final (2022 on) is opened. Round 1 is not evidence for any of them.

**What was and was not read for them.**
- Read:
  - `CLAUDE.md`; this folder's `APPROVED.md` (all of it), `BRIEF.md`, this README with the lead's addendum, D01 to D05,
    `RECONCILIATION.md`, `SIGNAL-COUNTS.md` (counts of weights, no returns) and `ENGINE-NOTES.md`;
  - `research/CONVENTIONS-STOCKS.md` 1.2 in full;
  - the five league-4 notes: stocks-against-their-peers, night-and-day and dated-demand in full; what-lasts in parts
    (its summary, parts 0.9 to 0.12 and parts 1b to 1d); practitioner-rules for its verdicts only;
  - `2026-11-29-scheduled-flows.md`, section F; `STRATEGY_REGISTRY.md`.
- Not opened:
  - anything in `research/reports/`, including round 1's `round1.md` and `round1-notes.md`, which the lead's brief for
    this task listed. The brief's "Not allowed" and the analyst's standing rule both keep that folder closed;
  - `research/audits/`, anything under `data/`, and any price file;
  - conventions 1.3, which is not yet issued. No draft assumes a value for its opening-auction charge.
- The round-1 facts used are only those quoted in `APPROVED.md`, `SIGNAL-COUNTS.md` and the lead's brief:
  - only D04.n1 showed choice beyond chance (twin p 0.002, the same before costs), and it lost money to the
    opening-auction charge; D04's baseline and its five-night neighbour showed none;
  - D01's and D05's picks were mostly the same jumpy stocks, renewed for 35 to 49 sessions, with a beta of about 1.5 and
    no edge over the volatility-matched twins;
  - D02 showed no sign of choice beyond chance in any variant.
- No setting was chosen from a round-1 return, with one declared exception: D06's window is D04.n1's, because testing
  that one finding on new years is what D06 is for.

| Id | Second try for | Rule in one line | The one big change | Why | Family | Twin | t | Trades in round 2 (estimate) | Cost per round trip | Gross edge needed: break-even / three round trips |
|---|---|---|---|---|---|---|---|---|---|---|
| D06 | D04 | Each night hold the 20 stocks with the highest mean night return over 252 nights, closing auction to opening auction | The window: 252 nights instead of 21, which is D04.n1's setting; nothing else changes | Round 1's one finding, tested on years where it was not found. Persistence over years is what the night-and-day evidence is about | night_day_clientele | `stock_swap`, volatility quintile | 2.0 | ~10,080 (20 a night) | ~0.85 bp at the close + c_open, conventions 1.3's charge at the open (not assumed) | 0.85 bp + c_open / three times that |
| D07 | D01 (and stands for D05) | Each session buy the four stocks with the lowest five-session residual against their sector fund, divided by their own residual volatility; hold five sessions; 20 positions | The ranking: the residual in units of its own residual volatility (Avellaneda and Lee's s-score idea), instead of in percent | D01's bottom four were the widest distributions: the same jumpy names, renewed 86% of the time | liquidity_provision | `stock_swap`, volatility quintile | 2.0 | ~1,000-1,800 (T0); ~285 if renewals stay at D01's 86% | ~1.7 bp | 1.7 / ~5 bp |
| D08 | D03 | Buy a quarterly payer at the close ten sessions before the ex-date predicted from its own ex-date four quarters back; sell at the last close before the actual ex-date, after at most ten sessions | The entry date: a predicted ex-date ten sessions ahead, instead of the actual one five sessions ahead | D03's four-session hold was set by the read-ahead limit; the published premium is about the predicted month | dividend_demand | `stock_swap`, volatility quintile | 2.0 | ~800-1,000 (T0) | ~1.7 bp | 1.7 / ~5 bp |

**No second try for D02 or D05.**
- **D02 (the two-session RSI pullback).** In round 1 it showed no sign of choice beyond chance, in its baseline or in any
  of its three neighbours (no trend filter; trades at the opens; IBS below 0.25), per the lead's summary. A second try
  answers something round 1 showed. With nothing to answer, any change would be a new idea picked after a null result,
  and every extra run raises the luck bar for the other entrants. The practitioner note's other families are CONTESTED
  or DEAD ("Verdicts in one place"), so none would be a better-evidenced replacement.
- **D05 (the trading-hours residual).** It shares D01's machinery and its round-1 result: 481 entries, 87% of its daily
  picks renewed, holdings of 38 sessions in the same high-beta names (`SIGNAL-COUNTS.md`), and no edge over its twins
  (the lead's summary). D07 changes the shared machinery (the ranking variable), so D07 serves both. A standardized D05
  would be a near-copy of D07 with the nights left out, and a fourth trial.

**Counting and the luck bar.**
- Second tries are counted per draft (the lead's call 1 above). Three of the five allowed are used. D02 and D05 use
  none, and none can be added once any 2020-2021 result exists (`APPROVED.md`). With no neighbours, round 2 adds three
  runs, and league 4 has 22 trials in all.
- The week's limit: the owner's "Yes, both" covers these runs. They add three trials in a calendar week already past
  six, which round 2's report should say, as round 1's did.
- Round 2's luck test is the field-wide SPA test (the lead's call 2). As a rough guide, the formula used for round 1
  above gives, over round 2's two years (my arithmetic):
  - for a field of the three second tries, E_3 ≈ 0.4228 × 0.43 + 0.5772 × 1.16 ≈ 0.85, so the best of three no-edge
    rules shows an annual Sharpe ratio of about 0.60 by chance;
  - if all 22 trials count, E_22 ≈ 0.4228 × 1.69 + 0.5772 × 2.13 ≈ 1.94, a bar of about 1.37.
  - Which field round 2 uses is the lead's call.

**Before the run (for the lead and the builder).**
1. **Classes.** D06 is D04's class with D04.n1's parameters: no code change. D07 needs a third value of D01's `signal`
   parameter (`standardized`) or a new class; D01's `residual` and `raw` must keep giving the weights already recorded.
   D08 needs a new class (`predicted_dividend_run_up`): D03's class refuses a lead above five sessions
   (`RECONCILIATION.md`, D03 item 3), while D08 never reads `known["exdate"]` more than one session ahead.
2. **The panel.** Round 2's panel with `history_from` = 2016-01-04, as in round 1, so the 252-night window, the
   120-session beta and scale, and four past dividends are all in place on 2020-01-02.
3. **Counts first.** A signal-only count of D07 and D08 on round 1's panel (weights and dates only, no returns, as in
   `SIGNAL-COUNTS.md`) would show before the run whether D07's renewals stay near D01's (the 300-trade risk) and how
   often D08's 20 places fill. It reads no 2020-2021 price.
4. **The look-ahead test.** D06's 252-night window and D08's dividend history (D4 is at least 242 sessions back) do not
   fit the test's 80-session short panels, so their points fall back to the 400-session or full panel, as D01's did for
   its beta.
5. **The opening charge.** Only D06 trades at the open, so only D06's "money after costs" depends on conventions 1.3.
   No draft assumes the measured value.
6. **Ids.** As for D01 to D05, D06 to D08 keep their draft ids in the ledger and are not registered as H-cards unless one
   survives to the final.

**Files:** `D06-night-winners-one-year.md`, `D07-standardized-sector-residual-reversal.md`,
`D08-predicted-dividend-run-up.md`.
