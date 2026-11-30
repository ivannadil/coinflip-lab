---
id: D07
title: Second try for D01. Each session buy the four top-200 stocks whose five-session fall against their sector fund is largest in units of their own residual volatility, and hold each for five sessions
family: liquidity_provision
status: DRAFT
second_try: true
responds_to: D01
novelty: decay remainder
engine: stocks
strategy: sector_residual_reversal
params:
  bar_minutes: 30
  signal: standardized
  formation_sessions: 5
  hold_sessions: 5
  picks_per_session: 4
  max_positions: 20
  beta_window: 120
  beta_min_sessions: 80
  stress_only: false
  rising_sectors_only: false
'null': stock_swap
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2010-01-01'
neighbors: []
sources:
- Avellaneda & Lee (2010), Quantitative Finance 10(7) (abstract)
- Blitz, Huij, Lansdorp & Verbeek (2013), Journal of Financial Markets 16(3) (abstract)
- de Groot, Huij & Zhou (2012), Journal of Banking & Finance 36(2) (abstract; CXO and Quantpedia summaries, secondary)
- Hameed & Mian (2015), JFQA 50(1-2) (abstract; CXO on the 2010 draft, secondary)
- Da, Liu & Schaumburg (2014), Management Science 60(3) (abstract; CXO, secondary)
- Baldi-Lanfranchi, Collin-Dufresne & Daniel (2026), NBER w35840 (abstract)
- Dai, Medhat, Novy-Marx & Rizova (2024), FAJ 80(2) (abstract; Dimensional Q&A, PRACTITIONER; partly evidence against)
- Novy-Marx & Velikov (2016), RFS 29(1) (abstract; the 2015 draft's low-volatility result is a snippet, UNVERIFIED)
- Bahcivan, Dam & Gonenc (2023), EFMA 2023 paper (full text, extracted; working paper)
- Hendershott & Menkveld (2014), JFE 114(3) (abstract)
- Nagel (2012), RFS 25(7) (NBER abstract)
- Khandani & Lo (2007), Journal of Investment Management 5 (abstract)
- Jegadeesh, Luo, Subrahmanyam & Titman (2025), RFS 38(12) (abstract; evidence against for falls on news)
---

## Why this second try exists (what round 1 showed)
Round 1 ran 2016-04 to 2019-12. These facts come from `SIGNAL-COUNTS.md` (counts of weights, no returns), `APPROVED.md`
and the lead's brief for this draft. I did not open the round-1 report.
- **D01 renewed instead of rotating.** It made 523 entries in round 1, not the 3,300 to 3,700 its draft estimated. Of its
  3,696 daily picks, 3,173 (86%) were keys already held and due out that day, so they were renewed. An average holding
  lasted 35.3 sessions instead of five.
- **The same jumpy names.** The most-held keys were high-beta stocks (FCX, NVDA, MU, AMAT, AMD and oil producers), each
  held through 540 to 840 of round 1's 945 sessions.
- **On returns** (the lead's summary): a beta of about 1.5 and no edge over the volatility-matched twins.
- **D01's raw neighbour rotated** as its draft expected (3,379 entries, holdings of 5.5 sessions). D05, which shares
  D01's machinery, renewed like D01 (481 entries, 87% renewals, holdings of 38.3 sessions).

What this says about the ranking. D01 ranks on the residual in percent. A **residual** is the part of a stock's return
that its sector fund did not share. D01's four picks are the far tail of the day's spread of residuals across 200 stocks,
and that tail is filled by the stocks whose residuals are widest in both directions. A 6% fall in five sessions is
ordinary noise for a stock whose five-session residual has a standard deviation of 7%. It is a rare event for a stock
whose standard deviation is 2%. D01 cannot tell the two apart, so it keeps buying the widest distributions.

## The one big change, and why it is one change
- **The change: rank on the residual divided by the stock's own residual volatility,** z = e / σ5. This measures how
  unusual the fall is for that stock, in standard deviations of its own five-session residual. Lowest z first.
- **Everything else is D01's.** The residual e is D01's, unchanged: the same five-session formation to 15:30, the same
  sector fund, the same monthly beta. The volatility comes from the same regression that sets the beta, over the same
  120 sessions, so no new window and no new data enter. The eligible set (in practice), four picks a session, the
  renewals, the five-session hold, 20 positions of 5%, the closing auctions and the twin are all D01's.
- **Why only this.**
  - The owner's method allows one big change per second try (`APPROVED.md`).
  - Round 1 left two explanations for the renewals. One is the scale (this draft). The other is the builder's: a beta
    fixed for the month lets a trending sector leak into the residual (`APPROVED.md`, signal-only counts). Changing both
    would leave round 2 unable to say which one mattered. The lead chose the scale for this second try, and the beta is
    left as D01 has it.
- **Why it serves D05 too.** D05 differs from D01 only in leaving the nights out of the formation, and it renewed the
  same way. Its second try would be this change again, so D07 tests the change once (README, "Second tries").

## Originality
**What remains of a published effect after decay**, in the niche that capacity keeps open (as for D01).
- Avellaneda and Lee (2010) trade each stock's residual against its sector ETF, measured in units of the residual's own
  standard deviation. Their "s-score" counts how many standard deviations the residual sits from its own mean, so the
  reference point is the stock's own recent history. Their sector-ETF strategies had a net Sharpe ratio of 1.1 over
  1997-2007, with "a similar degradation after 2002". The peers note rates the simple residual-reversion rule WEAKENED.
- Residual reversal itself is ALIVE in the notes, from D01's literature: Blitz et al. 2013; Da, Liu and Schaumburg 2014;
  Hameed and Mian 2015; Baldi-Lanfranchi, Collin-Dufresne and Daniel 2026; Blitz et al. 2023.
- Not published, as far as the notes go: the standardized form at a one-week hold, long-only, in the monthly top 200
  since 2016, against random stocks of the same volatility.

Graveyard: as for D01. H018, L09 and H008 were fund versions, and the brief admits single-stock residual reversal. D07 is
not a filter on D01: no stock is removed; only the order of the ranking changes.

## Mechanism
- **Who must trade and who is paid** (as for D01). A holder who must sell now, for reasons unrelated to value, pays for
  speed. Liquidity providers take the other side and are paid by the rebound (average pressure 0.49%, half-life 0.92
  days: Hendershott and Menkveld 2014). The part of a fall that the sector did not share is more often pressure, and
  falls unwind faster than rises (Da et al.; Baldi-Lanfranchi et al.).
- **Why measure the fall against the stock's own noise.** The pay is for absorbing an unusual order that carries no news.
  A stock's everyday residual noise is not such an order. A fall measured in units of the stock's own residual standard
  deviation is a better stand-in for an unusual push than a fall in percent, which mostly measures how jumpy the stock
  is.
  - Avellaneda and Lee's s-score is built this way (above).
  - Bahcivan, Dam and Gonenc (working paper, CRSP 1992-2021; CONTESTED in the night-and-day note) define overnight jumps
    against the stock's own recent volatility. Jumps reverse over one to five days, more for drops than for rises, and
    more in low-volatility stocks: by day 1, about 49% of a negative jump in the lowest-volatility quintile, against 14%
    in the highest.
  - Novy-Marx and Velikov's 2015 draft (snippet, UNVERIFIED): industry-relative reversal traded only among
    low-volatility stocks was one of two high-turnover strategies with significant net spreads.
- **What it should do to the picks** (my expectation, T0): fewer of the jumpiest names, picks spread across volatility
  quintiles, and fewer renewals, because a few wide distributions no longer own the tail.
- **Why it persists** (as for D01). Providing liquidity ties up capital and loses when volatility jumps (Khandani and Lo
  2007). The pay is highest when providers are short of capital (Nagel 2012). The turnover is too high for large funds.

## Prediction
When a stock in the month's top 200 is among the four lowest five-session standardized residuals, buying it in that
day's closing auction and holding it five sessions earns more than buying a random top-200 stock of the same volatility
quintile at the same close and holding it as long. The standardized residual is the stock's return minus beta times its
sector fund's return, measured to 15:30, divided by its own residual volatility scaled to five sessions. In round 2
(2020-2021), net of costs, the rule's mean daily excess return is positive with t ≥ 2.0, and it beats its
volatility-matched stock-swap twin (p ≤ 0.05).

Reported, not a gate: fewer renewals than D01, and a smaller share of picks in the highest volatility quintile.

## Rules
The machinery is D01's, with one change: the ranking variable. It is restated here in full, and the two new terms are
marked. All fields are those of `research/CONVENTIONS-STOCKS.md` version 1.2, as built (`ENGINE-NOTES.md` in this
folder). The builder's readings of D01 in `RECONCILIATION.md` (the D01 and D05 items 1 to 5) apply. Bar prices
(`o, h, l, c`) are raw. Every comparison across days uses total returns built from `night` and from ratios of two prices
of the same session.

### Terms
- Session d, bar b. **L(d) = n_bars[d] − 2**, which equals `close_bars()[d] − 1` (engine notes P14): the last bar that
  ends at or before the 15:45 decision (bar 11, 15:00 to 15:30, on a full session; bar 5, 12:00 to 12:30, on a 13:00
  early close).
- **P(d,k)** = c[d, b*, k], where b* is the largest b ≤ L(d) with a finite c[d, b, k]: the last trade at or before
  15:30. Undefined if bars 0 to L(d) have no trade.
- **The sector fund** of key k in month m: f = SECTOR_FUNDS[sector[d,k]], in the order XLB, XLE, XLF, XLI, XLK, XLP,
  XLU, XLV, XLY for 0 to 8, read on the month's first session and fixed for the month. For the fund:
  n_f[j] = ref[f].night[j], O_f[j] = ref[f].O[j], C_f[j] = ref[f].C[j], and P_f(d) is built from ref[f].c exactly as P
  is.
- **Daily total return** of an earlier session j: r(j,k) = (1 + night[j,k]) × C[j,k] / O[j,k] − 1. For the fund:
  r_f(j) = (1 + n_f[j]) × C_f[j] / O_f[j] − 1.
- **Today to 15:30:** y(d,k) = (1 + night[d,k]) × P(d,k) / O[d,k] − 1. y_f(d) is the same for the fund.
- **Formation return over F = 5 sessions:** R(d,k) = (1 + y(d,k)) × Π over j = d−4 … d−1 of (1 + r(j,k)) − 1, from the
  close of d−5 to 15:30 of d. R_f(d) is the same for the fund.
- **The beta's sessions:** J(m,k) = the sessions among the 120 panel sessions before the first session of month m where
  both r(j,k) and r_f(j) are finite (f is month m's sector fund). n(m,k) = their number.
- **Beta, once a month:** β(m,k) is the least-squares slope, with an intercept, of r(j,k) on r_f(j) over J(m,k).
  Undefined if n(m,k) < 80.
- **Residual:** e(d,k) = R(d,k) − β(m,k) × R_f(d), where m is the month of d.
- **New: residual volatility, once a month.**
  - u(j,k) = r(j,k) − β(m,k) × r_f(j) for each j in J(m,k).
  - σ1(m,k) = the sample standard deviation of u(j,k) over J(m,k), with n(m,k) − 1 in the denominator. u differs from
    the regression's residuals only by the intercept, a constant, so σ1 is the standard deviation of the regression's
    residuals.
  - σ5(m,k) = √5 × σ1(m,k): the standard deviation of a five-session residual, if daily residuals were independent.
  - Sessions where r(j,k) or r_f(j) is missing are left out of J(m,k), for σ1 exactly as for β. Nothing is filled in.
  - σ5(m,k) is undefined when β(m,k) is undefined, and when σ1(m,k) is not finite or not above 0.
- **New: standardized residual.** z(d,k) = e(d,k) / σ5(m,k).

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Eligible:** U[d,k] = 1; sector[d,k] between 0 and 8; β(m,k) and σ5(m,k) defined; e(d,k) defined (R, R_f and β all
   finite, so a key whose fund has no 15:30 price that session is not eligible). σ5 is defined whenever β is, unless
   all of a key's residuals in the window are equal, which no traded stock shows. So the eligible set is D01's.
2. **Today's picks:** take the eligible keys that are not already held with an exit session later than d. Sort them by
   z(d,k), lowest first (ties: key name, ascending). The first four are today's picks (fewer if fewer are eligible).
3. **Renew, sell, buy** (as D01):
   - a pick that is held and whose exit session is d is **renewed**: its exit session becomes d + 5, and nothing is
     traded;
   - a held key whose exit session is d and that is not a pick is **sold** in the closing auction of d;
   - a pick that is not held is **bought** in the closing auction of d, with exit session d + 5.

   At most 20 keys are then held, by construction: at most 16 with exit sessions d+1 to d+4, and today's four picks.
4. **Weights:** N[d,k] = 1/20 for every key held after step 3, and 0 for every other key. W[d+1, b, k] = N[d,k] for
   every bar b < n_bars[d+1]. Weights change only at closes.

### Which returns are earned
A key bought at the close of session j earns the close-to-close total returns of sessions j+1 to j+5: the night after
j, then each session's bars, through the close of j+5. Each renewal adds five more sessions. At steady state the rule
holds 20 positions of 5%.

### Corporate actions, early closes, halts and the universe
As for D01:
- **Ex-dividend, split and spin-off days:** the signal and the volatility are built from total returns, so an
  ex-dividend drop is neither a fall nor noise. A position held over an ex-date earns the dividend through `night`.
- **Early-close sessions:** the decision is at 12:45 with L(d) = 5, and trades are at the 13:00 close.
- **Leaving the universe:** a held key that leaves the top 200 is kept until its exit session. It cannot be renewed,
  because a renewal needs U = 1.
- **Halts and missing bars:** the rule does not test for them. On a session with no daily bar, the held weight stays
  until the first transition the engine can fill (engine notes E1), and the move across the gap is counted (E2). A key
  held into a year with no bar file is filled at the official open and close (P2).
- **Stopping trading:** a held key that stops trading is ended by the engine (section 4; engine notes E3).
- **Missing data:** a key with a missing input, σ5 included, is not eligible that session. Nothing is filled in.

### Ties
Ranking ties go to the key name, ascending. No price is compared with a level built from another day's prices.

### Position size
1/20 of capital per key, at most 20 keys, never more than 1 in total. No leverage, no short side.

## Neighbours
None. A second try is one run (`APPROVED.md`).

## When each input is known
- `sector`, β(m,k) and σ5(m,k): before the month starts, from the 120 sessions before it.
- r(j,k) and r_f(j) for j ≤ d−1: after the close of j.
- night[d,k], O[d,k] and the fund's: from bar 1 of d (after the opening auction).
- P(d,k) and P_f(d): at 15:30, the end of bar L(d).
- U[d,k]: on session d.

Everything is known at the 15:45 decision. Orders go to the closing auction of d.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"` (section 9), deciding, as for D01. Each trade keeps its entry close, exit close
and weight, and moves to a random top-200 stock in the same 60-session volatility quintile on the entry day that the
twin does not already hold over the span. D01's picks sat mostly among the jumpiest stocks, so its twin drew mostly from
the top quintile. D07's picks should spread across quintiles, and each twin trade follows its own pick's quintile.
Reported, not deciding: the unmatched twin, and the beta and alpha against SPY.

## Baseline parameters and why
- **The standardization (the one change):** Avellaneda and Lee's way of reading a residual, in units of its own standard
  deviation. The residuals and the window are D01's own (the 120 sessions that set the sector and the beta), so the
  yardstick, its beta and its scale come from one regression and are fixed for the month together.
- **The beta's window, not a separate one.** Avellaneda and Lee use 60-day windows. A second window would be a second
  change, and a scale updated every session would mix the beta's monthly clock with another one.
- **Zero as the reference, not the residual's own mean.** Avellaneda and Lee measure the residual from its own mean.
  D01's residual has no intercept, and keeping D01's numerator keeps the change to one. Over five sessions, five times a
  120-session intercept is small and noisy (my reading).
- **Sample standard deviation (n − 1):** the lab's convention for volatility (the twin's; engine notes T4).
- **√5:** a factor common to every key, so it does not change the ranking. It makes z read as standard deviations of a
  five-session residual.
- **Everything else** (the sector fund and its beta, the five-session formation and hold, no skipped day, four picks a
  session, 20 positions, closing auctions, equal weights): D01's, for D01's reasons.

## Expected trades in round 2, costs and feasibility
- **Start:** 2020-01-02 on round 2's panel, built with `history_from` = 2016-01-04 as in round 1. `sector`, β and σ5 for
  January 2020 then come from the 120 sessions before it.
- **Trades:** four picks a session over about 505 sessions gives 2,020 picks. Entries are the picks less the renewals.
  - At D01's round-1 renewal rate (86%: 523 entries from 3,696 picks): about 285 entries, below the 300 the owner's rule
    asks for.
  - At the rate of D01's raw neighbour (about 9%: 3,379 entries from 3,696 picks; my arithmetic): about 1,850.
  - My expectation (T0): standardizing removes the advantage of scale that put the same wide distributions in the tail
    week after week, so most of the renewals should go, leaving about 1,000 to 1,800 entries. If the renewals come from
    the fixed beta's leak rather than from the scale, D07 renews like D01 and misses the 300 (see "Why it may fail").
  - A signal-only count of D07 on round 1's panel (weights only, no returns, as in `SIGNAL-COUNTS.md`) would settle this
    before the run, without reading any 2020-2021 price.
- **Holding time:** five sessions, longer when renewed. Exposure is about 100% once 20 positions are held.
- **Turnover:** with few renewals, 20% of capital bought and 20% sold at each close, about 5,000% a year one way.
- **Cost per round trip:** both sides in the closing auction, at max(0.15, rest half-spread) + 0.35 bp a side: about
  1.7 bp for a $100 stock with a one-cent spread (1.2 bp at $200, 2.7 bp at $50). No order goes to the opening auction,
  so conventions 1.3 does not change it. At full rotation that is about 0.86% of capital a year (252 × 4 × 1.7 bp / 20),
  and 1.7% with costs doubled.
- **Gross edge per trade needed:** about 1.7 bp to break even; about 5 bp under the lab's three-round-trip rule.
- **Published size per trade:** as for D01, about 14 to 30 bp per one-week long trade, in samples from 1963-2009 (the
  notes' arithmetic, halving long-short spreads). Avellaneda and Lee give no size per trade on the opened page. Both
  clear 5 bp if the effect survived; no test after 2016 exists.

## Why it may fail
- **D01's risks remain.** There is no test of residual reversal on the top 200 after 2016. The large-cap reversal fund
  UTRN lagged the S&P 500 and closed. News leaks into a weekly signal, and the lab has no earnings dates. High-turnover
  names may continue rather than reverse (Medhat and Schmeling). The sector map is coarse (nine funds, no
  communication-services or real-estate fund). The long leg carries crash risk.
- **The change may miss the cause.** The builder's explanation for D01's renewals, a beta fixed for the month that lets
  a trending sector leak into the residual, is left as it is. Standardizing shrinks that leak only in proportion to each
  stock's volatility. If the leak drives the renewals, D07 renews much as D01 did: about 285 trades in round 2, below
  the league's 300, and again a few names.
- **A stale scale in a volatility jump.** σ5 is fixed from the 120 sessions before the month. In March 2020, residual
  volatility rose most in the stocks the news hit hardest (my expectation, T0). Measured against last quarter's calm,
  their falls look the most unusual, so D07 buys the stocks of the news, and moves on news tend to continue. D01 had the
  same exposure, measured in percent.
- **Unusual falls are often news.** A calm stock that falls 8% on earnings has a large z, and the lab has no earnings
  dates. Reversals are weaker after earnings announcements (Jegadeesh et al. 2025). Standardizing may raise the share of
  earnings-day falls among the picks (my expectation, T0).
- **The biggest bounces may be in the jumpiest stocks.** Higher volatility means "faster, initially stronger reversals"
  (Dai et al. 2024). Moving away from those stocks may give up the largest rebounds per trade.
- **The standardized sector-ETF rule decayed** after 2002, by its own authors' account (Avellaneda and Lee).
- **Cost sensitivity:** low. Costs are about 0.9% a year at full rotation.

## t hurdle
2.0. A replication of a published, peer-reviewed single-stock effect (residual and within-industry reversal: Blitz et
al. 2013; Da, Liu and Schaumburg 2014; Hameed and Mian 2015), in the standardized sector-ETF form of a published strategy
(Avellaneda and Lee 2010), long-only, in the papers' direction. The standardization is the published way of measuring
the same effect, not a second effect. That is why this is not D05's case: D05 joined two different effects and carries
3.0. If the lead reads D07 as new, its hurdle is 3.0.

## Tombstone
- Paper kill rules from the bootstrap: halve the size at the 95th-percentile drawdown, suspend at the 99th. Review after
  six consecutive months below the median twin.
- Retire if the measured round-trip cost over 100 trades is above 1.5 times the model.
- Retire if the sector map stops covering the universe (more than a fifth of the top 200 with `sector = -1`).
- **This is the second try for D01, and it stands for D05 too.** If D07 fails any of round 2's conditions (the look-ahead
  test, money after costs, its matched twins at p 0.05 or less, at least 300 trades), or, as a champion, round 2's
  field-wide luck test, residual reversal against the sector funds ends in league 4: no third try.

## Sources note
Avellaneda and Lee are in `research/papers/2026-11-29-stocks-against-their-peers.md` (topic 4), with D01's reversal
sources (topics 1 and 2). `2026-11-29-what-lasts-in-single-stocks.md` has Dai et al. and Jegadeesh et al. (part 1b),
Novy-Marx and Velikov (part 0.10), Hendershott and Menkveld (part 1c) and Khandani and Lo (part 1d). Bahcivan et al. are in
`2026-11-29-night-and-day-in-single-stocks.md` (topics 2 and 5). `post_publication_from` is D01's: the first date after
de Groot et al.'s 1990-2009 sample. Avellaneda and Lee's 1997-2007 sample ends earlier, so round 2 is after both.
Round-1 facts are from `SIGNAL-COUNTS.md`, `APPROVED.md` and the lead's brief. Engine behaviour is cited from
`ENGINE-NOTES.md` and `RECONCILIATION.md` in this folder.
