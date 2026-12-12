# The stacking program (2026-12-12)

Paper research only. Written before any stack result exists and before any signal below has been run on a stack's
panel. Its inclusion rule (section 4) is fixed by this commit: nothing is added to or dropped from Stack 1 because of a
result.

## 1. What the owner asked

- After the stacking video (`research/drafts/stack-reel/`): "this might seem more promising than what we already did
  ... if needed, we can even scrap those ideas to pursue this one ... I give you full permission to scrap what we have
  already if this is more promising and be brutally honest."
- "We can use our own creativity ... lots of research, basically like papers ... find out what indicators are
  slightly correlated ... like 20 or so a week, like even more."
- "Some of the rules like t=3 is like not realistic ... we can even rewrite the rules. I'm open to anything. I just
  want like the best success." (`RULES-V2.md`)
- "I don't want really there to be like so many bots that like it gets confusing."

## 2. The answers, brutally honest

1. **Stacking is a better direction than testing single ideas one by one.** It is not better because the video's 2.77
   is real (coin flips reproduced it). It is better because single weak signals cannot be shown to work on the
   lab's years of data, and a stack whose signals are fixed in advance pools their evidence.
2. **Scrapping the running bots would gain nothing.** They run themselves, cost nothing, and their live records are
   the only evidence the lab cannot overfit. D09's paper stage and Alpaca mirror are the plumbing a stack bot would
   use. H004 and H007 are the only rules that have passed the gates.
3. **Many signals, yes. Picked by our own backtests, no.** Every signal goes into one stack by a written rule, before
   any result. Testing 20 a week and keeping the ones that look good is the coin-flip trap.
4. **The rules:** two are miscalibrated, and `RULES-V2.md` fixes them by measurement. Card first, every trial counted,
   the twins, one lockbox look and the forward test stay.
5. **One bot.** The end state is one stack bot. New ideas become signals inside it, never new bots.
6. **What the research says to expect** (section 3): stacks of public signals mostly buy diversification, not edge.
   The likeliest result of a fair test is H041's: a smooth curve and no edge over its twins. My guess is about one
   chance in five that Stack 1 beats its twins. If it does, it is the best result the lab has had.

## 3. What the research found (three notes, 2026-12-12; 75 signals)

- **Funds** (`research/papers/2026-12-12-stack-catalog-cross-asset-fund-signals.md`, XA01-XA25). After 2008 in liquid
  ETFs: 3 ALIVE (all on thin evidence), 10 WEAKENED, 11 CONTESTED, 1 DEAD (turn of the month).
  - The closest live version of a long-only multi-signal ETF stack: GMOM (momentum and trend over 50+ ETFs, since
    2014) made 7.7% a year net over ten years, against 7.9% for its peer category, a Sharpe of about 0.47.
  - The two live long-short versions: AQR Style Premia 0.54 net, AQR Managed Futures 0.31 net.
  - The extra ETFs that add the most independent breadth: USO (oil; at most 0.36 with any held fund), DBA
    (agriculture, 0.35), UUP (dollar, -0.46 with SPY), FXY (yen, -0.06 with SPY), and an international or
    inflation-linked bond fund (BWX or TIP).
- **Stocks, price and volume** (`...-stock-price-signals.md`, SP01-SP35). In large caps after 2005: 6 ALIVE, 7
  WEAKENED, 19 CONTESTED (mostly never tested after the original paper), 3 DEAD.
  - The 35 signals fall into about seven overlapping clusters.
  - US momentum's Sharpe: 0.85 before 2000, 0.08 after (secondary source).
  - The large-cap reversal ETF (UTRN) lagged the S&P 500 and was closed in 2025.
- **Stocks, events, and stacks of stock signals** (`...-stock-events-and-composites.md`, SE01-SE15). Events: 5 ALIVE
  (in-sample only), 4 WEAKENED, 4 CONTESTED, 2 DEAD.
  - Independent signals in large caps since 2003: about 2 (Green, Hand and Zhang). This is contested: DeMiguel et al.
    find 15 net of costs outside the smallest stocks.
  - Composites out of sample, before costs, broad universes: Sharpe about 1.3 to 1.9. Net of costs, 1.36 (1988-2014),
    with no significant gain in the largest fifth of stocks.
  - About half of the return survives publication.
  - AQR's large-cap multi-style fund made 13.63% a year, against 13.74% for the Russell 1000 (2013-2026).
  - A long-only portfolio keeps about half of the long-short spread.

## 4. Stack 1: the fund stack (first, and the only one now)

**Inclusion rule (fixed now):**
- Every signal in the cross-asset catalog whose verdict is ALIVE or WEAKENED is included.
- So is any signal whose data the lab holds when the card is written, including data from any download the owner
  approves before then.
- Excluded: a signal that is the same rule as a card whose lockbox the lab has already opened, because its result
  from 2022 on has been seen. That removes XA19, the month-end 60/40 flow, which is H004's rule.
- The lab's own earlier verdicts play no part.
- What the rule gives:
  - **With the data held today: 11 signals.**
    - XA01 slow trend; XA02 fast trend;
    - XA03 cross-asset relative momentum; XA05 country momentum;
    - XA08 five-year reversal; XA09 equity yield, from the funds' stored dividends;
    - XA11 curve-slope timing; XA14 same-month seasonality;
    - XA15 November to April; XA20 the FOMC cycle;
    - XA23 the relative T-bill rate.
  - **With FRED's Treasury yields: 12 signals.** XA10, Treasury curve carry, is added (FRED DGS1, DGS2, DGS5, DGS7,
    DGS10, DGS20 and DGS30; the funds' durations are declared in the card).
- XA09 needs only the dividends and raw closes already stored in the lab's daily files, so it counts as held.
- Six of them (XA01, XA02, XA03, XA11, XA20, XA23) are relatives of single rules the lab rejected. XA15 is H016, which
  never had enough trades to be judged alone. They stay in, which can only work against the stack, never for it.

**Design outline** (the card and its spec fix the details before any data run):
- **Universe:** the 21 held funds, plus USO, DBA, UUP, FXY, TIP and BWX if the owner approves the download. Idle cash
  earns T-bills.
- **Sleeves:** each signal is one sleeve with its own long-only target weights, as its catalog definition states. No
  leverage.
- **Weights:** each sleeve's share is proportional to 1 / its declared volatility, declared from the assets it holds
  and never measured on its results (as in H041). The stack's weight in each fund is the sum across sleeves, netted
  before trading. Trades below a fixed band are skipped.
- **Costs:** the lab's fund cost for the 21 funds. A higher cost, declared in the card, for the added ETFs, whose
  early spreads are unknown. Double costs at G4.
- **Twins:** the whole stack's position pattern shifted in time (as H041).
- **Neighbours (at most four, declared in the card):** equal capital instead of equal risk; adding the CONTESTED
  signals; monthly rebalancing only; and with or without the added ETFs.
- **Window:** from the first session all funds exist to 2021-12-31. Then one lockbox look on the owner's yes.

**Steps:**
1. The owner's decisions: rules v2; the download.
2. If v2: build it, then run fresh noise tests (funds, stocks and stacks), each at most 5%.
3. The card, by the rule above, committed before any data run.
4. Build: spec, then a builder, then tests written blind from the spec, then an independent review.
5. One counted run. If it passes: an audit, the lockbox look (the owner's yes), the red-team memo, shadow, then paper.
6. If it fails: write it up and stop. No second public-signal stack to find one that passes; that is the coin-flip
   trap.

No running bot, live file or schedule is touched by any of this.

## 5. Stack 2: stocks (not now)

The evidence is weakest exactly where the lab trades: large caps after costs. The lab's stock prices start only in
2016, and the stock lockbox and promotion path does not exist yet. Revisit if Stack 1 works or longer stock history
arrives (PROJECT_STATUS Needs you 00d).

## 6. Fewer bots

- No new bots. A new idea becomes a signal in a stack card.
- Today's bots keep running unchanged until a stack bot passes. Then each is folded in or retired on the owner's word.
- After finals, a watched change: one daily message instead of several.
