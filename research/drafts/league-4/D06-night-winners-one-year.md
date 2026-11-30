---
id: D06
title: Second try for D04. Each night hold the 20 top-200 stocks with the highest average overnight return over the last 252 nights, bought in the closing auction and sold in the next opening auction
family: night_day_clientele
status: DRAFT
second_try: true
responds_to: D04
novelty: decay remainder
engine: stocks
strategy: night_winners_night_only
params:
  bar_minutes: 30
  window_nights: 252
  min_present_share: 0.95
  picks: 20
  skip_exdate_nights: true
'null': stock_swap
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2014-01-01'
neighbors: []
sources:
- Lou, Polk & Skouras (2019), JFE 134(1) (full text, extracted)
- Aboody, Even-Tov, Lehavy & Trueman (2018), JFQA 53(2) (full text, extracted)
- Lachance (2023), Review of Financial Economics 41(4) (abstract; CXO on the 2015 version and Kinlay 2024, secondary and PRACTITIONER)
- Glasserman, Krstovski, Laliberte & Mamaysky (2025), arXiv 2507.04481 (full text; working paper)
- Haghani, Ragulin & Dewey (2022), Elm Wealth, "Night Moves" (PRACTITIONER, full text extracted; evidence against)
- Berkman, Koch, Tuttle & Zhang (2012), JFQA 47(4) (abstract; CXO, secondary)
- Bogousslavsky (2021), JFE 141(1) (abstract; 2017 thesis chapter, full text extracted)
- Ardia, Aymard & Cenesizoglu (2025), IRFA 105 (abstract; working version on ar5iv)
---

## Why this second try exists (what round 1 showed)
Round 1 (2016-04 to 2019-12) had no finalist. What it showed for D04 is taken from `APPROVED.md` (last section) and from
the lead's brief for this draft. I did not open the round-1 report.
- Of D04's three runs, only the one-year neighbour (D04.n1, a 252-night window) chose better than chance. Its picks beat
  their volatility-matched twins with p = 0.002, and the p-value was the same before costs.
- It still lost money after costs, to the opening-auction charge of conventions 1.2. Every pick is sold at the official
  open, and version 1.2 charges that sale the quoted half-spread at 09:31.
- D04's own 21-night window and its 5-night neighbour showed no choice beyond chance.

So round 1 found one thing. A stock's average night over a year says which stocks will have better nights than random
stocks of the same jumpiness. D06 tests that one finding on two years where it was not found: round 2, 2020-2021. D06 was
written after reading round 1, so round 1 is not evidence for it (`APPROVED.md`). Round 1's D04 runs will be re-costed
under conventions 1.3 for information only (`APPROVED.md`); that re-costing is not evidence for D06 either, and it
cannot change this draft.

The cost question is being answered separately. Conventions 1.3 will charge an order filled at the official open the
measured cost of the opening auction instead of the 09:31 quoted half-spread. That changes the charge, not the rule.
This draft assumes no value for it.

## The one big change, and why it is one change
- **The change: the formation window is 252 nights instead of 21**, twelve times longer. This is D04.n1's setting. Every
  other line of D04 is kept, so in code D06 is D04's class (`night_winners_night_only`) with `window_nights: 252`.
- **Why it is the big change.** The night-and-day evidence is about persistence. A stock's overnight returns stay high
  "for weeks to years": up to five years in Lou, Polk and Skouras's Figure 2. A 21-night mean mostly measures last
  month's news. A 252-night mean measures the slow, persistent part, which is what the clientele story is about (see
  Mechanism).
- **Why nothing else changes.**
  - Round 2 is meant to test round 1's one finding. A second change would make round 2 test a rule that round 1 never
    ran, and the finding itself would stay untested.
  - The other changes that suggest themselves all answer round 1's loss: fewer nights, a cheaper sale, skipping costly
    stocks. A setting chosen because round 1 lost money is a setting chosen from a result. The cost is being measured
    instead (conventions 1.3).
  - The owner's method allows one big change per second try (`APPROVED.md`).

## Originality
**What remains of a published effect after decay**, as for D04.
- In sample, night persistence in large stocks is strong: Lou, Polk and Skouras (1993-2013) and Aboody et al.
  (1992-2013; the largest size decile shows 1.32 points a week, t = 23.5).
- The one-year horizon is published. Lachance estimates each stock's overnight bias over a year (1995-2014 in the working
  version, secondary). Glasserman et al. find a night-to-night correlation of 0.29 from one year to the next in S&P 500
  stocks, 2000-2021 (a correlation, not a trading test).
- After 2014 the one large-stock trading test, Elm's two-year sort on S&P 500 stocks, made no money at 1 bp per trade
  (PRACTITIONER).
- Not published: a test on the monthly top 200 against random stocks of the same volatility on the same nights.

Graveyard: as for D04. H001 and H012 bet on the market's own night premium. This rule's twin holds random stocks on the
same nights, so that premium cancels. D06 is not a filter on D04: nothing is added, the window changes in kind (a month
becomes a year), and it is the draft's one second try under the owner's rule.

## Mechanism
- **Who trades at the open.** Individuals and attention-driven retail investors (D04's sources). Small trades cluster
  near the open (Lou, Polk and Skouras). Robinhood users react to overnight moves, mostly within about an hour (Ardia et
  al. 2025). Overnight-up, day-down patterns are strongest in stocks that recently drew retail attention (Berkman et al.
  2012).
- **Who trades in the day.** Institutions: quarterly changes in institutional ownership load on day returns, not on
  night returns (Lou, Polk and Skouras).
- **Who is paid.** A stock with a persistent opening-demand clientele opens high against its previous close, again and
  again. The overnight holder sells to that demand in the opening auction.
- **Why a year.** A clientele is a slow trait of a stock, so it should be measured over a long window.
  - Persistence lasts up to five years (Lou, Polk and Skouras, Figure 2). The one-year correlation is 0.29 (Glasserman).
  - A 252-night mean has twelve times as many nights as a 21-night mean. If nights were independent, its noise would be
    about √12 ≈ 3.5 times smaller (my arithmetic).
  - One news night (an earnings gap, a takeover jump) weighs 1/252 of the signal instead of 1/21. Much of the night
    return is news exposure (Glasserman), and news does not recur on a schedule. A habit does.
- **Why it persists** (as for D04). Holding at night and selling at the open every day ties up capital. Overnight margins
  are higher, and lending fees are charged only on overnight positions (Bogousslavsky 2021). Two auction trades a day
  cost money (Elm). Clienteles' habits change slowly.

## Prediction
When a top-200 stock is among the 20 with the highest average night return over the last 252 nights, buying it in the
closing auction and selling it in the next opening auction earns more than doing the same with a random top-200 stock
of the same volatility quintile on the same night. In round 2 (2020-2021), net of costs, the rule's mean daily excess
return is positive with t ≥ 2.0, and it beats its stock-swap twin (p ≤ 0.05).

## Rules
Fields are those of `research/CONVENTIONS-STOCKS.md` version 1.2, as built (`ENGINE-NOTES.md` in this folder). The
builder's readings of D04 in `RECONCILIATION.md` (D04 items 1 to 4) apply unchanged. Conventions 1.3 changes only the
charge for the sale at the official open.

### Terms
- **night[j,k]:** the total return from the close of j−1 to the open of j, with dividends and spin-offs credited and
  splits undone (section 2).
- Session d; L(d) = n_bars[d] − 2 (= `close_bars()[d] − 1`). **P(d,k)** is the last trade in bars 0 to L(d), at or
  before 15:30; undefined if there is none.
- **Signal:** S(d,k) = the mean of the finite values of night[j,k] over j = d−251 … d (252 nights, today's included).
  Defined only if at least 240 of the 252 are finite (⌈0.95 × 252⌉ = 240, computed with the guard of `RECONCILIATION.md`,
  D04 item 2). Nights before the panel's first session count as missing. As in D04, the window does not depend on U.

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Eligible:** U[d,k] = 1; P(d,k) finite (the stock has traded today); S(d,k) defined; session d+1 exists in the
   panel; known["exdate"][d+1,k] = 0 exactly (no dividend, split or spin-off at the next open; a NaN flag does not
   count as 0).
2. **Picks:** the 20 eligible keys with the highest S(d,k) (ties: key name, ascending), or fewer if fewer are eligible.
3. **Weights:** N[d,k] = 1/20 for each pick, and 0 otherwise. W[d, b, k] = 0 for every bar of every session. So each
   pick is bought in the closing auction of d and sold in the opening auction of d+1 (the change from N[d] to
   W[d+1, 0] = 0 is filled at O[d+1]).

### Which returns are earned
Each pick earns night[d+1,k], from the close of d to the open of d+1. A stock picked on consecutive sessions is sold at
each open and bought again at each close, so each night is its own trade and pays its own round trip. With a one-year
window the ranking changes slowly, so most of each night's picks will be the previous night's (my expectation, T0).

### Corporate actions, early closes, halts and the universe
- **Ex-date nights are skipped** (step 1), as in D04. The night into an ex-dividend date is a dividend-capture trade, and
  splits and spin-offs are skipped by the same flag. The signal's nights are total returns, so past ex-dates do not look
  like losses.
- **Early-close sessions:** decision at 12:45, purchase at the 13:00 close. The night that follows is a normal one.
- **Weekend and holiday nights** are held like any other.
- **Halts:** a pick whose next session has no daily bar cannot be sold at that open. The engine keeps it until the first
  transition it can fill, and counts the move across the gap (engine notes E1 and E2). A key that stops trading is
  ended by the engine (section 4; E3).
- **Universe:** a pick needs U[d,k] = 1 on session d.
- **Missing data:** a key with a missing input is not eligible that session. Nothing is filled in.

### Ties
No price is compared with a level from another day. Ties in S go to the key name, ascending.

### Position size
1/20 per pick, at most 20, never more than 1 in total. All capital is in cash during every trading session.

## Neighbours
None. A second try is one run (`APPROVED.md`).

## When each input is known
- night[d,k]: from bar 1 of d (after the opening auction). Earlier nights: after their own opens.
- P(d,k): at 15:30.
- known["exdate"][d+1,k]: readable five sessions ahead; the rule reads one session ahead.
- U[d,k]: on session d.

Everything is known at the 15:45 decision. Orders go to the closing auction of d. The sale goes to the opening auction
of d+1.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"`, deciding. Each night trade moves to a random top-200 stock in the same
60-session volatility quintile on the entry day, held on the same night. The market's own night premium is in both, so
the rule wins only by choosing better stocks for the night. This is the test D04.n1 passed in round 1. Round 2 repeats
it on new years.

The match matters. High-volatility and high-beta stocks earn more at night (Hendershott, Livdan and Rösch;
Bogousslavsky's thesis), so an unmatched twin would hand the rule a beta edge. The unmatched twin and the beta and alpha
against SPY are reported, not deciding.

## Baseline parameters and why
- **252 nights (the one change):** one year, the lab's usual count of sessions in a year (as in H006's and D01.n3's
  one-year VIX medians). It is Lachance's estimation window and Glasserman et al.'s persistence horizon, and it sits
  inside the five years of persistence in Lou, Polk and Skouras.
- **At least 240 of the 252 nights present:** D04's 95% rule, unchanged.
- **The mean of total-return nights, 20 picks, auction to auction, ex-date nights skipped:** D04's settings, for D04's
  reasons. Lou, Polk and Skouras put corporate events in the night; 20 is a tenth of the universe, the papers' decile;
  the papers and Elm use auction prices or opens; the ex-day premium is D03's subject.

## Expected trades in round 2, costs and feasibility
- **Panel:** round 2's, built with `history_from` = 2016-01-04 as in round 1, so the 252-night window is full on the
  first scored session, 2020-01-02.
- **Trades:** 20 a night on every session that has a next session. That is about 20 × 504 ≈ 10,080 in round 2 (2020
  has 253 sessions and 2021 has 252; there is no pick on the panel's last session). In round 1's signal-only count,
  D04.n1 made exactly 20 a night, 5,020 in a full year (`SIGNAL-COUNTS.md`). This is far above the 300 the owner's rule
  asks for.
- **Holding time:** one night. **Turnover:** the whole book is bought at every close and sold at every open, about
  25,000% a year one way.
- **Cost per round trip:**
  - the closing side: max(0.15, rest half-spread) + 0.35 bp, about 0.85 bp for a $100 stock with a one-cent spread
    (0.6 bp at $200, 1.35 bp at $50);
  - the opening side: whatever conventions 1.3 charges an order filled at the official open (the measured auction cost
    in place of the 09:31 quoted half-spread). Call it c_open. This draft assumes no value for it;
  - the round trip is about 0.85 bp + c_open, paid on all capital every session: 252 × (0.85 + c_open) bp of capital a
    year. For illustration only: a c_open of 1, 2 or 4 bp gives 1.85, 2.85 or 4.85 bp a night, or about 4.7%, 7.2% or
    12.2% of capital a year, and twice that with costs doubled.
- **Gross edge per night needed:**
  - to make money: the picks' mean night return over cash must exceed 0.85 bp + c_open. That return includes the
    market's own night premium, which every stock held at night earns;
  - to beat the twin: the picks must beat random stocks of the same quintile on the same nights. Both pay similar costs
    (similar prices and spreads), so costs nearly cancel there. Round 1's p-value was the same before and after costs;
  - the lab's three-round-trip feasibility bar is about 3 × (0.85 + c_open) bp over the average stock.
- **Published size per night**, the long leg over the average stock (my arithmetic in the night-and-day note): 3.6 bp
  (Lou, Polk and Skouras with midquote opens), 6.7 bp (with VWAP opens), 7.6 bp (Lachance's one-year bias group) and
  13 bp (Aboody's largest decile, halved). All come from samples ending in 2013-2014. After 2014 it is at most about 1
  to 2 bp, if Elm's zero at 1 bp per trade holds.

## Why it may fail
- **Costs decide the money test.** Round 1's version beat its twins and lost money at the 1.2 charge. If the auction
  cost measured for 1.3 is close to that charge, D06 fails "money after costs" however well it chooses.
- **Round 1's finding may be partly luck.** It was the best of 19 runs. If the run used the default 500 twins, 0.002 is
  the smallest p-value the test can give (1/501): the rule beat every twin. With no edge anywhere, the chance that at
  least one of 19 independent runs reaches p ≤ 0.002 is about 4% (my arithmetic; the runs are not independent). So the
  finding is unlikely to be luck alone, but the best of 19 overstates its size, and round 2 may show less.
- **The newest large-stock evidence is against it.** Elm's two-year version made nothing at 1 bp per trade after 2014.
  The market's own night premium faded at index and futures level in 2021-2025 (calendar note, via the night-and-day
  note); that affects the money test, not the twin.
- **One big night can dominate a year's mean.** A +20% earnings or takeover night adds 20%/252 ≈ 8 bp to the mean (my
  arithmetic). That is more than the 3.6 to 7.6 bp a night that separates the published winners from the average stock.
  Such a stock can stay among the 20 for a year, and a takeover target then trades flat at the deal price and wastes a
  place. D04's one-month window had the same problem for a month. No change is made for it (one change only).
- **2020-2021 were unusual nights:** the March 2020 crash, news-heavy nights through the pandemic, and a retail-trading
  boom. Robinhood users' contrarian buying was stronger during COVID-19, with more of it in larger firms (Ardia et al.).
  A clientele measured over 2019 may have moved.
- **Market structure since 2023** (retail overnight trading) is a question for the held-back final, not round 2.
- **Competing explanation:** a beta or volatility tilt, which the matched twin handles.

## t hurdle
2.0. A replication of a published, peer-reviewed single-stock effect (Lou, Polk and Skouras 2019, JFE; Aboody et al.
2018, JFQA), with the one-year estimate of a published rule (Lachance 2023, RFE), traded on its long leg.

## Tombstone
- Paper kill rules from the bootstrap: halve at the 95th-percentile drawdown, suspend at the 99th. Review after six
  consecutive months below the median twin.
- Retire if the measured round-trip cost over 300 nights is above 1.5 times the model.
- Retire if the opening auction stops being the main opening price, for example if extended-hours trading takes over
  price discovery or the exchanges change the auction.
- **This is D04's one second try.** If D06 fails any of round 2's conditions (the look-ahead test, money after costs, its
  matched twins at p 0.05 or less, at least 300 trades), or, as a champion, round 2's field-wide luck test, night winners
  at night end in league 4: no other window and no third try.

## Sources note
Every source is in `research/papers/2026-11-29-night-and-day-in-single-stocks.md` (topics 1, 2, 4, 6 and 7, and the
measurement notes), as for D04. `post_publication_from` is the first date after Lou, Polk and Skouras's 1993-2013 sample
(Aboody et al. also end in 2013), as for D04. Round 2 lies after those samples and after Lachance's working version
(1995-2014). It lies inside Glasserman et al.'s 2000-2021 correlations and, if a practitioner summary is right, inside the
published Lachance sample (1995-2021, UNVERIFIED). Only the held-back final (2022 on) is after every source. Round-1 facts
are from `APPROVED.md`, `SIGNAL-COUNTS.md` and the lead's brief. Engine behaviour is cited from `ENGINE-NOTES.md` and
`RECONCILIATION.md` in this folder.
