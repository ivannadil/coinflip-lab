---
id: D04
title: Each night hold the 20 top-200 stocks with the highest average overnight return over the last 21 nights, bought in the closing auction and sold in the next opening auction
family: night_day_clientele
status: DRAFT
novelty: decay remainder
engine: stocks
strategy: night_winners_night_only
params:
  bar_minutes: 30
  window_nights: 21
  min_present_share: 0.95
  picks: 20
  skip_exdate_nights: true
'null': stock_swap
t_hurdle: 2.0
drafted: '2026-11-29'
post_publication_from: '2014-01-01'
neighbors:
- label: one-year window (252 nights)
  params:
    window_nights: 252
- label: one-week window (5 nights)
  params:
    window_nights: 5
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

## Why this draft exists
The night-and-day note's strongest single-stock fact: stocks with high recent overnight returns keep earning high
overnight returns, for weeks to years, and give much of it back during the day. Close-to-close returns hide this,
because the two halves cancel. So only a rule that holds one half of the session can use it. The owner also asked for
volume, and this rule trades about 20 times a night.

## Originality
**What remains of a published effect after decay.**
- Lou, Polk and Skouras (1993-2013) and Aboody et al. (1992-2013) found it in large stocks. Aboody's largest size
  decile shows 1.32 points a week, t = 23.5.
- After 2014 the one large-stock trading test found no money at 1 bp per trade (Elm Wealth, practitioner).
- Glasserman et al. still find year-to-year persistence (correlation 0.29) in S&P 500 stocks to 2021, but that is a
  correlation, not a trading test.

The test here: the top 200 since 2016, against random stocks held on the same nights.

Graveyard: H001 (SPY overnight) and H012 (gold overnight) were rejected. They bet on the market's own night premium.
This rule's twin holds random stocks on the same nights, so the market's night premium cancels and only the choice of
stocks is tested. That is a single-stock effect, which the brief admits.

## Mechanism
- **Who trades at the open.** Individuals and attention-driven retail investors:
  - small trades cluster near the open (Lou, Polk and Skouras);
  - Robinhood users react to overnight moves, mostly within about an hour (Ardia et al. 2025);
  - overnight-up, day-down patterns are strongest in stocks that recently drew retail attention (Berkman et al.
    2012).
- **Who trades in the day.** Institutions: quarterly changes in institutional ownership load on day returns, not on
  night returns (Lou, Polk and Skouras).
- **Who is paid.** A stock with a persistent opening-demand clientele has a persistently high open relative to the
  previous close. The overnight holder sells to that demand in the opening auction.
- **Why it persists:**
  - arbitrage would mean holding overnight and selling at the open every day;
  - overnight margins are higher, and lending fees are charged only on overnight positions (Bogousslavsky 2021);
  - two auction trades a day cost money (Elm);
  - clienteles' habits change slowly.

## Prediction
When a top-200 stock is among the 20 with the highest average night return over the last 21 nights, buying it in the
closing auction and selling it in the next opening auction earns more than doing the same with a random top-200 stock
of the same volatility quintile on the same night. Net of costs, the rule's mean daily excess return is positive with
t ≥ 2.0, and it beats its stock-swap twin (p ≤ 0.05).

## Rules
Fields are those of `research/CONVENTIONS-STOCKS.md` version 1.1, as built (`ENGINE-NOTES.md` in this folder).

### Terms
- **night[j,k]:** the total return from the close of j−1 to the open of j, with dividends and spin-offs credited and
  splits undone (section 2).
- Session d; L(d) = n_bars[d] − 2 (= `close_bars()[d] − 1`). **P(d,k)** is the last trade in bars 0 to L(d), at or
  before 15:30; undefined if there is none.
- **Signal:** S(d,k) = the mean of night[j,k] over j = d−20 … d (21 nights, today's included), over the finite
  values. Defined only if at least ⌈0.95 × window⌉ are finite: 20 of 21 in the baseline, 240 of 252 and 5 of 5 in the
  neighbours.

### The decision at 15:45 of every session d (12:45 on an early-close session)
1. **Eligible:** U[d,k] = 1; P(d,k) finite (the stock has traded today); S(d,k) defined; session d+1 exists in the
   panel; known["exdate"][d+1,k] = 0 (no dividend, split or spin-off at the next open).
2. **Picks:** the 20 eligible keys with the highest S(d,k) (ties: key name, ascending), or fewer if fewer are eligible.
3. **Weights:** N[d,k] = 1/20 for each pick, and 0 otherwise. W[d, b, k] = 0 for every bar of every session. So each
   pick is bought in the closing auction of d and sold in the opening auction of d+1 (the change from N[d] to
   W[d+1, 0] = 0 is filled at O[d+1]).

### Which returns are earned
Each pick earns night[d+1,k], from the close of d to the open of d+1. A stock picked on consecutive sessions is sold
at each open and bought again at each close, so each night is its own trade and pays its own round trip.

### Corporate actions, early closes, halts and the universe
- **Ex-date nights are skipped** (step 1). The night into an ex-dividend date is a dividend-capture trade, which is
  D03's subject. Splits and spin-offs are skipped too, so that one rule covers all three. The signal's nights are
  total returns, so past ex-dates do not look like losses.
- **Early-close sessions:** decision at 12:45, purchase at the 13:00 close; the night that follows is a normal one.
- **Weekend and holiday nights** are held like any other. Elm reports weekend long-short returns about 1.5 times
  weekday nights.
- **Halts:** a pick whose next session has no daily bar cannot be sold at that open. The engine keeps it until the
  first transition it can fill and counts the move across the gap (engine notes E1 and E2). A key that stops trading
  is ended by the engine (section 4; E3).
- **Universe:** a pick needs U[d,k] = 1 on session d.

### Ties
No price is compared with a level from another day. Ties in S go to the key name.

### Position size
1/20 per pick, at most 20, never more than 1 in total. All capital is in cash during every trading session.

## Neighbours (each differs in kind; declared before any run)
1. **One-year window** (`window_nights: 252`): Lachance estimates each stock's overnight bias over a year, and
   Glasserman et al.'s persistence is measured year to year. A long window also dilutes single news nights: an
   earnings gap becomes one night in 252 rather than one in 21. It starts in January 2017.
2. **One-week window** (`window_nights: 5`): Aboody et al. sort weekly. In their data a shorter, more recent window
   gives a larger spread (weeks +1 to +4: 1.76, 1.48, 1.33 and 1.21 points).

The other half of the session (intraday winners held by day) was not made a neighbour. Its published size is below
three round trips at open-plus-close cost, and gate G7 would fail the baseline if that neighbour lost money (README).

## When each input is known
- night[d,k]: from bar 1 of d (after the opening auction). Earlier nights: after their own opens.
- P(d,k): at 15:30.
- known["exdate"][d+1]: five sessions ahead.
- U[d,k]: on session d.

Orders go to the closing auction of d. The sale goes to the opening auction of d+1.

## Coin-flip twin
`stock_swap` with `match="vol_quintile"`. Each night trade moves to a random top-200 stock of the same volatility
quintile, held on the same night. The market's own night premium is in both, so the rule wins only by choosing better
stocks for the night.

The match matters: high-volatility and high-beta stocks earn more at night (Hendershott, Livdan and Rösch;
Bogousslavsky's thesis), so an unmatched twin would hand the rule a beta edge. The unmatched twin and the beta and
alpha against SPY are reported, not deciding.

## Baseline parameters and why
- **A 21-night window:** Lou, Polk and Skouras's one-month sort, the canonical design (JFE 2019).
- **The mean of total-return nights:** Lou, Polk and Skouras put dividends and splits in the night, and `night` does
  the same.
- **20 picks:** a tenth of the universe, the papers' decile.
- **Auction to auction:** Lou-Polk-Skouras's open, Lachance's and Elm's rules all use auction prices or opens.
  Market-on-close and market-on-open orders do not cross the spread in the market (night-and-day note, point 4),
  although the engine still charges half-spreads (costs below).
- **Skip ex-date nights:** keeps the ex-day premium out (night-and-day note, measurement notes).

## Expected trades, costs and feasibility
- **Start: April 2016**, the universe's first month. The one-year neighbour starts in January 2017.
- **Trades:** 20 a session, about 5,000 a year, about 18,500 in round 1.
- **Holding time:** one night.
- **Turnover:** the whole book is bought at every close and sold at every open, about 25,000% a year one way.
- **Cost per round trip:**
  - one closing side at the rest-of-day half-spread: about 0.85 bp for a $100 stock with a one-cent spread;
  - one opening side at the measured `open` half-spread, taken when spreads are widest (not read for this draft);
  - if the opening half-spread is twice the rest-of-day one, the round trip is about 2.2 bp; at three times, about
    2.7 bp. Call it 2 to 4 bp, or 1.7 bp if the open costs no more than the rest of the day;
  - at 2.5 bp: 6.3% of capital a year, and 12.6% with costs doubled.
- **Gross edge per night needed:** about 2.5 bp to break even. The three-round-trip rule asks about 7.5 bp (about
  5 bp if the open costs no more than the rest of the day).
- **Published size per night.** These are long-leg figures over the average stock, my arithmetic in the night-and-day
  note, for 1992 to 2014:
  - 3.6 bp: Lou-Polk-Skouras with midquote opens;
  - 6.7 bp: Lou-Polk-Skouras with VWAP opens;
  - 7.6 bp: Lachance;
  - 13 bp: Aboody's largest decile, halved.
  - At most about 1 to 2 bp after 2014, if Elm's zero at 1 bp per trade holds.
- **Feasibility:** the in-sample midpoint (about 7 bp) sits at the bar (about 7.5 bp). The post-2014 reading is below
  it. This is the weakest draft on this count; the README says why it is kept.

## Why it may fail
- **The notes' verdict: WEAKENED.**
  - Elm (practitioner): no money at 1 bp per trade over the eight years to mid-2022 in S&P 500 stocks.
  - The effect shrinks with size.
  - Much of the night-minus-day gap is news exposure (Glasserman et al.).
- **Costs.** The whole book trades twice a day. Gate G4 (costs doubled) needs a gross return above about 12% a year
  over cash.
- **The opening price.** The rule sells in the opening auction, so it collects the high open that buyers pay for
  (Berkman et al.'s "hidden cost of buying at the open"). But the engine charges the measured opening half-spread on
  that sale.
- **One-off news.** A single earnings gap or takeover jump can put a stock at the top of the 21-night window for a
  month. The lab cannot see news. A takeover target trades flat at the deal price afterwards and simply wastes a place.
  The one-year neighbour dilutes this.
- **Market structure since 2023.** Retail 24-hour and overnight trading may have moved opening demand away from the
  auction (not researched; night-and-day note, gaps). The held-back final (2022 on) is where that would show.
- **Competing explanation:** a beta or volatility tilt, which the matched twin handles.

## t hurdle
2.0. A replication of a published, peer-reviewed single-stock effect (Lou, Polk and Skouras 2019, JFE; Aboody et al.
2018, JFQA), traded on its long leg.

## Tombstone
- Paper kill rules from the bootstrap: halve at the 95th-percentile drawdown, suspend at the 99th. Review after six
  consecutive months below the median twin.
- Retire if the measured round-trip cost over 300 nights is above 1.5 times the model.
- Retire if the opening auction stops being the main opening price, for example if extended-hours trading takes over
  price discovery or the exchanges change the auction.

## Sources note
Every source is in `research/papers/2026-11-29-night-and-day-in-single-stocks.md` (topics 1, 2, 4, 6 and 7, and the
measurement notes). `post_publication_from` is the first date after Lou, Polk and Skouras's 1993-2013 sample (Aboody
et al. also end in 2013). Engine behaviour is cited from `ENGINE-NOTES.md` in this folder.
