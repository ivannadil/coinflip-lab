---
id: D05
title: New idea. Each session buy the four top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for five sessions
family: liquidity_provision
status: DRAFT
novelty: intersection
engine: stocks
strategy: trading_hours_residual_reversal
params:
  bar_minutes: 30
  component: trading_hours
  signal: residual
  formation_sessions: 5
  hold_sessions: 5
  picks_per_session: 4
  max_positions: 20
  beta_window: 120
  beta_min_sessions: 80
'null': stock_swap
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2020-01-01'
neighbors:
- label: raw trading-hours return, no sector adjustment (the published day-return sort)
  params:
    signal: raw
- label: today's session only (open to 15:30), a one-session formation
  params:
    formation_sessions: 1
- label: hold ten sessions (two picks a session, still at most 20 positions)
  params:
    hold_sessions: 10
    picks_per_session: 2
sources:
- Barardehi, Bogousslavsky & Muravyev (2022), SSRN 4069509 (abstract, conference slides and CXO summary; working paper)
- Glasserman, Krstovski, Laliberte & Mamaysky (2025), arXiv 2507.04481 (full text; working paper)
- Lou, Polk & Skouras (2019), JFE 134(1) (full text, extracted)
- Blitz, Huij, Lansdorp & Verbeek (2013), Journal of Financial Markets 16(3) (abstract)
- Da, Liu & Schaumburg (2014), Management Science 60(3) (abstract; CXO, secondary)
- Baldi-Lanfranchi, Collin-Dufresne & Daniel (2026), NBER w35840 (abstract)
- Hendershott & Menkveld (2014), JFE 114(3) (abstract)
- Dai, Medhat, Novy-Marx & Rizova (2024), FAJ 80(2) (abstract; Dimensional Q&A, PRACTITIONER)
- Jegadeesh, Luo, Subrahmanyam & Titman (2025), RFS 38(12) (abstract)
- Bergsma, Fodor, Singal & Tayal (2020), Financial Management 49(3) (excerpt)
- Christensen, Timmermann & Veliyev (2025), JFE 167 (abstract)
---

## Why this draft exists
The owner asked for "a unique idea". **This is the slate's one new idea, and it is labelled as new.** It joins the
best-evidenced family, residual reversal (D01), to the night-and-day evidence about where a return comes from. The
claim is that a stock's move splits into two kinds:
- a fall made during trading hours is mostly trading pressure, which liquidity providers are paid to reverse;
- a fall made overnight is mostly news, which does not reverse.

So the residual is measured over trading hours only, and the nights are left out.

## Originality
**New: an intersection of two documented effects.**
1. Only the residual part of a return reverses (D01's literature: Blitz et al. 2013; Da, Liu and Schaumburg 2014;
   Baldi-Lanfranchi, Collin-Dufresne and Daniel 2026).
2. Portfolios formed on past intraday returns show short-term reversal, and portfolios formed on past overnight
   returns do not (Barardehi, Bogousslavsky and Muravyev 2022, 1963-2019: a three-factor alpha of −1.41% a month for
   the one-month intraday sort; working paper, numbers via CXO). The same authors read night moves as mostly news and
   day moves as mostly trading. Glasserman et al. (2025) find news exposure explains much of the night return.

Nobody in the notes has tested the residual reversal on the trading-hours part alone, at a one-week hold, or in the
top 200 since 2016.

This is also the evidence-based form of the plan's first idea, "a sharp fall the market did not share"
(`docs/STOCK-SCANNER-PLAN.md`). The plan held it 30 to 60 minutes, where large-stock reversal is dead after costs
(2026-11-28 half-hour note; Kitron and Wengrowicz). This draft moves it to the horizon of inventory pressure, whose
half-life is 0.92 days.

Graveyard: as D01. The fund versions (H018, L09, H008) were rejected, and the brief admits single-stock residual
reversal.

## Mechanism
- **Who must trade, and when.** Institutions trade during the day: quarterly changes in institutional ownership load
  on day returns, not night returns (Lou, Polk and Skouras 2019). A fund that must sell does so in trading hours, so
  its price pressure lands in the open-to-close return.
- **What lands at night: news.** Earnings are released before the open or after the close. The scanning note's data
  need is "an earnings calendar with before-open or after-close timing", and Bergsma et al. study "overnight earnings
  announcements". That most US earnings come out of hours is my own knowledge (T0), to be checked against a public
  page before registration. The opening auction prices that news: earnings jumps are priced efficiently after 2016
  (Christensen et al. 2025). Moves with news continue or stay (Savor 2012; the 11-28 scanning note), and reversals are
  weaker after earnings announcements (Jegadeesh et al. 2025).
- **So leaving out the nights leaves out most of the news,** including the earnings jumps the lab cannot date. That is
  the step the best residual-reversal versions take with an earnings calendar: Dai et al. (2024) say stripping
  earnings drift makes the signal "perform much better", and Collin-Dufresne and Daniel's 2014 draft set earnings
  days to zero. What remains is closer to pure pressure.
- **Who is paid, and why it persists:** as D01. Liquidity providers absorb the inventory and are paid by the rebound
  (average pressure 0.49%, half-life 0.92 days: Hendershott and Menkveld 2014). The pay survives because providing it
  needs capital, loses in volatility jumps, and turns over too fast for institutions after their costs.

## Prediction
When a top-200 stock is among the four lowest five-session trading-hours residuals (its open-to-close returns,
compounded, minus beta times its sector fund's, today's measured to 15:30), buying it in that day's closing auction
and holding it five sessions earns more than a random top-200 stock of the same volatility quintile bought at the same
close and held as long. Net of costs, the rule's mean daily excess return is positive with t ≥ 3.0, and it beats its
stock-swap twin (p ≤ 0.05).

Reported, not a gate: its average gain per trade over its twin is larger than D01's, because D01's signal includes
the nights.

## Rules
The machinery is D01's, with one change: the formation uses trading-hours returns only. It is restated here in full.
All fields are those of `research/CONVENTIONS-STOCKS.md` version 1.1, as built (`ENGINE-NOTES.md` in this folder).

### Terms
- Session d, bar b. **L(d) = n_bars[d] − 2**, which equals `close_bars()[d] − 1` (engine notes P14): the last bar
  ending at or before the 15:45 decision (bar 11 on a full session, bar 5 on a 13:00 early close).
- **P(d,k)** = c[d, b*, k], with b* the largest b ≤ L(d) where c[d, b, k] is finite; undefined if there is none.
- **The sector fund** of key k in session d: f = SECTOR_FUNDS[sector[d,k]] (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV,
  XLY for 0 to 8), fixed for the month. For it: O_f[j] = ref[f].O[j], C_f[j] = ref[f].C[j], n_f[j] = ref[f].night[j],
  and P_f(d) is built from ref[f].c as P is.
- **Trading-hours return** of an earlier session j: a(j,k) = C[j,k] / O[j,k] − 1, from the official open to the
  official close. **Today's, to 15:30:** x(d,k) = P(d,k) / O[d,k] − 1. For the fund: a_f(j) = C_f[j] / O_f[j] − 1 and
  x_f(d) = P_f(d) / O_f[d] − 1. These are ratios of two prices of the same session, so splits and dividends (which
  happen between sessions) never enter them.
- **Trading-hours formation return over F sessions:** Rd(d,k) = (1 + x(d,k)) × Π over j = d−F+1 … d−1 of
  (1 + a(j,k)) − 1. With F = 5: the open-to-close returns of sessions d−4 to d−1 and today's from the open to 15:30.
  Rd_f(d) is the same for the fund.
- **Daily total returns, for the beta only:** r(j,k) = (1 + night[j,k]) × C[j,k] / O[j,k] − 1, and
  r_f(j) = (1 + n_f[j]) × C_f[j] / O_f[j] − 1.
- **Beta, once a month:** β(m,k) is the least-squares slope, with an intercept, of r(j,k) on r_f(j) over the 120
  sessions before the first session of month m, using the sessions where both exist; f is month m's sector fund.
  Undefined with fewer than 80 such sessions (the window and the minimum that set `sector`; engine notes P7). This is
  D01's beta, so the only difference from D01 is the one change.
- **Residual:** ed(d,k) = Rd(d,k) − β(m,k) × Rd_f(d), where m is the month of d. The nights, night[j,k], do not enter
  the signal at all.

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Eligible:** U[d,k] = 1; sector[d,k] between 0 and 8; β(m,k) defined; ed(d,k) defined (every input in it finite).
2. **Today's picks:** take the eligible keys that are not already held with an exit session later than d. Sort them by
   ed(d,k), lowest first (ties: key name, ascending). The first four are today's picks (fewer if fewer are eligible).
3. **Renew, sell, buy:**
   - a pick that is held and whose exit session is d is renewed: its exit session becomes d + 5, and nothing is
     traded;
   - a held key whose exit session is d and that is not a pick is sold in the closing auction of d;
   - a pick that is not held is bought in the closing auction of d, with exit session d + 5.

   At most 20 keys are then held, by construction: at most 16 with exit sessions d+1 to d+4, and today's four picks.
4. **Weights:** N[d,k] = 1/20 for every key held after step 3, and 0 otherwise. W[d+1, b, k] = N[d,k] for every bar
   b < n_bars[d+1]. Weights change only at closes.

### Which returns are earned
A key bought at the close of session j earns the close-to-close total returns of sessions j+1 to j+5 (nights and
days both: the signal leaves out the nights, the holding does not), plus five more sessions for each renewal. At
steady state the rule holds 20 positions of 5%.

### Corporate actions, early closes, halts and the universe
- **Ex-dividend, split and spin-off days:** the signal uses same-session price ratios only, so these events cannot
  create a false fall. A held key earns dividends through `night`.
- **Early-close sessions:** decision at 12:45 with L(d) = 5; trades at the 13:00 close.
- **Universe:** a pick needs U[d,k] = 1. A held key that leaves the top 200 is kept to its exit session, but cannot be
  renewed.
- **Halts and missing bars:** the rule does not test for them. On a session with no daily bar the engine keeps the
  held weight until the first transition it can fill and counts the move across the gap (engine notes E1 and E2). A
  key held into a year with no bar file is filled at the official open and close (P2). A key that stops trading is
  ended by the engine (section 4; E3).
- **Missing data:** a key with a missing input is not eligible. Nothing is filled in.

### Ties
Ranking ties go to the key name. No price is compared with a level from another day.

### Position size
1/20 per key, at most 20 keys, never more than 1 in total.

## Neighbours (each differs in kind; declared before any run)
1. **Raw trading-hours return** (`signal: raw`): rank on Rd(d,k) itself. Barardehi et al.'s published sort is on raw
   intraday returns, at one month. This asks whether the sector adjustment adds anything once the nights are gone.
2. **Today's session only** (`formation_sessions: 1`): ed = x(d,k) − β × x_f(d), the fall made in today's session up
   to 15:30. The formation window is five times shorter.
   - Hendershott and Menkveld's one-day half-life says today's pressure is the freshest.
   - The end-of-day evidence says part of it comes back in the last half hour, before this rule buys.
   - So it asks whether enough is left for the next five sessions.
3. **Hold ten sessions** (`hold_sessions: 10`, `picks_per_session: 2`): twice the holding time, with picks halved so
   the book stays at 20 positions of 5%.

## When each input is known
- β(m,k) and `sector`: before the month.
- a(j,k) and a_f(j) for j ≤ d−1: after the close of j.
- O[d,k] and O_f[d]: from bar 1 of d.
- P(d,k) and P_f(d): at 15:30.
- U[d,k]: on session d.

Orders go to the closing auction of d.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"`. It is the same question as D01's: do these losers beat random stocks of the
same jumpiness held over the same sessions? Reported, not deciding: the unmatched twin, and the beta and alpha
against SPY.

## Baseline parameters and why
- **Everything except the formation is D01's,** for D01's reasons: the sector fund and its 120-session beta, a
  five-session formation and hold, four picks a session, 20 positions, the closing auction. Keeping them equal makes
  the comparison with D01 a test of the one change.
- **Trading hours from the official open to the official close:** the panel's own split of a session (`night` and
  `day`), the split Barardehi et al. and Lou, Polk and Skouras use.

## Expected trades, costs and feasibility
- **Start: May 2016,** as for D01. `sector` and β need at least 80 sessions in common, and April 2016 has about 60
  (engine notes P7). Build the panel with `history_from` = 2016-01-04.
- **Trades:** about 900 to 1,000 a year, or 3,300 to 3,700 in round 1 (my arithmetic, as for D01).
- **Holding time:** five sessions. Exposure about 100%. Turnover about 5,000% a year one way.
- **Cost per round trip:** about 1.7 bp (closing auction, both sides), or about 0.86% of capital a year.
- **Gross edge per trade needed:** about 1.7 bp to break even; about 5 bp under the three-round-trip rule.
- **Published size:** none for this form. The nearest is Barardehi et al.'s one-month reversal of the intraday sort,
  −1.41% a month long-short (raw, three-factor alpha, 1963-2019):
  - that is about 17 bp a week long-short, or about 8 bp per week-long trade on the long leg (my arithmetic,
    halving; T0);
  - the residual form could be about twice that (residual reversal is about twice the plain kind: Blitz et al. 2013),
    so perhaps 15 bp (T0);
  - both are above the 5 bp bar, but neither is a measurement of this rule.

## Why it may fail
- **It is new.** No source tests it, so the hurdle is t = 3.0.
- **The halves may pull the other way.** Lou, Polk and Skouras find intraday returns persist: stocks that rose by day
  keep rising by day, and their day-sorted portfolio shows mild one-month continuation close to close (1993-2013).
  Barardehi et al. find the intraday sort reverses at one month (1963-2019). Their samples and opens differ. If day
  persistence wins at a week, the day-losers keep losing by day while bouncing at night, and a rule that holds both
  halves nets little.
- **Trading hours carry news too:** FOMC statements at 14:00, intraday company news. The sector adjustment removes
  only the part the sector shares.
- **The first half hour digests the night's news.** Abnormal overnight returns fade within about 45 minutes of the
  open (Lachance), and overnight gains reverse in the first hour in attention stocks (Berkman et al.). So the
  trading-hours return of a stock that gapped on news partly measures the reaction to that news.
- **The earnings premise is T0.** If many top-200 companies report during trading hours, the earnings moves stay in
  the signal.
- **As D01:** crash risk in the long leg, a coarse sector map, and high-turnover names.
- **Cost sensitivity:** low (about 0.9% a year).

## t hurdle
3.0. A new combination that no source has tested.

## Tombstone
- Paper kill rules from the bootstrap: halve at the 95th-percentile drawdown, suspend at the 99th. Review after six
  consecutive months below the median twin.
- Retire if the measured round-trip cost over 100 trades is above 1.5 times the model.
- Retire if the sector map stops covering the universe (more than a fifth of the top 200 with `sector = -1`).
- Retire if US listed companies move earnings releases into trading hours in large numbers, which would remove the
  premise.

## Sources note
- **Night and day:** Barardehi et al., Glasserman et al., Lou, Polk and Skouras, Lachance and Berkman et al. are in
  `research/papers/2026-11-29-night-and-day-in-single-stocks.md` (topics 1 to 5); Barardehi et al. are also in "what
  lasts", part 6.
- **Residual reversal:** its sources, with Hendershott and Menkveld, Dai et al., Jegadeesh et al. and Collin-Dufresne
  and Daniel's draft, are in `2026-11-29-stocks-against-their-peers.md` (topic 1) and
  `2026-11-29-what-lasts-in-single-stocks.md` (part 1).
- **News and earnings:** Savor (2012) is in `2026-11-29-practitioner-rules-on-large-stocks.md` (topic 7). Bergsma et
  al. and Christensen et al. are in `2026-11-28-scanning-many-stocks-intraday.md` (topic 4).
- **The half-hour horizon:** Kitron and Wengrowicz and the half-hour verdict are in the 2026-11-28 half-hour and
  intraday-rules notes, as cited by the 2026-11-29 peers note (topic 4).
- **Engine behaviour** is cited from `ENGINE-NOTES.md` in this folder.
- `post_publication_from` is the first date after Barardehi et al.'s 1963-2019 sample. Round 1 (2016-2019) overlaps
  that sample; only round 2 is after it.
