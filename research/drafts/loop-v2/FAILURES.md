# What the failures teach (2026-12-16)

PAPER research only. Read-only: no strategy was run, no trial added, no gate touched. **Every card named below stays
rejected.** Nothing here reopens one.

**Sources.**
- Every failed card in the ledger: a backup copy of `var/lab.db`, made 2026-12-16 at 10:15 Pacific.
- Per-card numbers: `failures.csv`. Script: `classify_failures.py`. G9 bars: `g9_bars.py` and `g9_bars.out.txt`.
- Memory read first, every entry of `research/memory/lessons.yaml`: D09, D06, D08, league-4, H004, H007, H041, H040,
  H042, H043, H044. Also the registry, the bank and `research/drafts/stack-3/power/`.

## The record

- **75 ideas** are in the ledger, with **251 counted trials** and **8 lockbox looks**.
- **67 failed** (64 REJECTED, 3 FAILED_FINAL).
- **2 passed everything** (H004, H007) and run in shadow.
- **The held-back years were harder still.**
  - The two survivors weakened from 2022: H004 made +4.9% a year (t 1.86) and H007 +1.0% (t 0.44).
  - H005 passed every gate, then lost money there (-0.2% a year).

## How each card was put in one group

A card often fails several gates. Each card goes into the **first** group whose question it fails. The questions are
asked in the order evidence is built, and the order was written into the script before the counts were made:

1. **Edge before costs.** Was there a clear edge before costs? (estimated t before costs of 2 or more)
2. **Costs.** Did it survive costs? (positive after costs, and still positive at double costs)
3. **Twins.** Was it better than its coin-flip twins? (twins p 0.05 or less; at the lockbox, at least its median twin)
4. **Power.** Was there enough data to tell? (60 trades and 10 years; t at or above the card's hurdle)
5. **Market.** Was it more than a stake in the market? (alpha t of 2 or more; v1 cards)
6. **G9.** Did it survive the trial count? (deflated Sharpe ratio, DSR, of 0.95 or more)

**Every card is judged on the numbers of the look where it failed.** That look is its **where**, and there are three:
- the backtest: the gates before the lockbox, or a league round;
- the held-back years: the lockbox, or the stock league's final;
- fresh stocks: R001's one look at ranks 201 to 400.

League and bank cards answer the same questions from their own tests: money after costs, money at double cost, beating
the twins, and t.

"Before costs" is estimated as t after costs × (gross ÷ net). That works because costs barely change volatility.
- At the lockbox, one unit of costs comes from the card's own run before the lockbox.
- One card sits on the line: D06, at about t 2.0. The lab's own lesson for D06 calls it costs, and so does this memo.

**This memo was checked.** An independent agent recounted every card from the ledger copy before it saw these
numbers. All 67 groups matched.

It also found that the first version treated held-back looks unevenly. H005's lockbox was a seventh question, but the
league finals were judged on their own numbers. Now every card is judged at its own look, and "where" is reported
separately.

## The counts

| Why it failed | Cards | Share |
|---|---:|---:|
| No edge at all: nothing clear even before costs | 23 | 34% |
| Costs ate a clear edge | 6 | 9% |
| **Made money, but no better than its coin-flip twins** | **28** | **42%** |
| Power: beat its twins, but too little data to reach its t hurdle | 8 | 12% |
| Market exposure: beat its twins and its t hurdle, but alpha t below 2 | 1 | 1% |
| G9's trial count, and nothing else | 1 | 1% |
| **Total** | **67** | |

| Where it failed | Cards | Which, and why there |
|---|---:|---|
| In the backtest | 62 | |
| On the held-back years | 4 | H005 (no edge there), D06 (costs), D08 (twins), D09 (twins) |
| On fresh stocks | 1 | R001 (twins) |

**Which cards**
- **No edge at all (23).**
  - Fifteen intraday rules: L01, L02, L04, L05, L06, L09, L10, L11, L12, L13, L14, L15, L16, S07 and S09.
  - Also H020, H024, H028, H029, H032, H033 and H043.
  - And H005, on the held-back years. It had passed every backtest gate (t 3.11, twins p 0.0005). From 2022 it made
    -0.2% a year, and it trailed its median twin.
- **Costs (6).**
  - H001, H002 and H012 held a fund every night. A clear overnight premium before costs was gone after them.
  - L03, D04 and D06 traded 8 to 20 times a day.
- **No better than twins (28).**
  - Funds: H003, H010, H011, H013, H018, H022, H025, H026, H034, H035, H036, H038, H039, H040, H041, H042 and H044.
  - Intraday: L07 and L08.
  - Stocks: H037, D01, D02, D03, D05, D07, D08, D09 and R001.
- **Power (8).** H006, H008, H009, H017, H021, H027, H030 and H031.
- **One each.** Market exposure: H019. G9 alone: H023.

**By kind of data**

| | No edge | Costs | Twins | Power | Market | G9 | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Funds, daily | 7 | 3 | 17 | 8 | 1 | 1 | 37 |
| Intraday | 15 | 1 | 2 | 0 | 0 | 0 | 18 |
| Stocks | 1 | 2 | 9 | 0 | 0 | 0 | 12 |

**Over time**

| | No edge | Costs | Twins | Power | Other | Total |
|---|---:|---:|---:|---:|---:|---:|
| Batch 1 (11-22) | 1 (H005) | 3 | 4 | 3 | 0 | 11 |
| Batch 2 and the intraday leagues (11-29) | 21 | 1 | 9 | 5 | 2 (H019, H023) | 38 |
| Stock league and R001 (11-30 to 12-01) | 0 | 2 | 8 | 0 | 0 | 10 |
| December cards (H037 to H044) | 1 | 0 | 7 | 0 | 0 | 8 |

**Gate by gate.** 38 cards failed at the gates before the lockbox, and a card can fail several. G9 failed 36 times, G8
34, G2 26, G3 26, G5 18, G4 10, G7 10, G6 3 and G1 2.

## What each group teaches

**1. The twins test is what kills most ideas.**
- 28 of 67 cards made money after costs (median +5.5% a year) and still did no better than their twins.
- Nine of them even cleared their own t hurdle: H003, H022, H034, H035, H038, H039, H040, H041 and H044.
- So a significant return is not an edge. When a rule holds risky assets, it earns what holding them earns.
- December's long-only cards learned this three times (H041, H042 and H044), and their lessons say so.
- H043, the long-short version, took the market out and showed no edge at all.

**2. Intraday rules and rules that trade every day die on costs, or had nothing to begin with.**
- 16 of the 18 intraday rules had no edge or lost it to costs.
- The loop did learn this: no intraday card has been written since 11-29.

**3. Power fails quietly.**
- 8 rules beat their twins but fell short of t 3, the hurdle for a new idea.
- Take each measured edge at face value. Each card's data covers 19 to 29 years. To reach t 3, the cards would need 45
  to 103 years, and H009 would need 660.
- More of the same data cannot fix this. Only a larger edge, more independent bets a year, or a much longer history
  could.
- Six of the 28 twins failures were near misses (p 0.05 to 0.10). That is the same problem, seen through the twins test.

**4. G9 rarely decides on its own, but it is closing whole families.**
- G9 failed for 36 of 38 cards, almost always beside other gates.
- It was the only failure once: H023, with a DSR of 0.945 against 0.95, when event_risk_premium held 18 trials.
- The bar a new card (with 5 trials) would face today, as an annual Sharpe ratio, from the lab's own formula:

| Family | Trials so far | 5 years of stocks | 20 years of funds | 29 years of funds |
|---|---:|---:|---:|---:|
| (a new family) | 0 | 1.27 | 0.63 | 0.53 |
| bond_index_flows (H007) | 4 | 1.42 | 0.71 | 0.59 |
| lead_lag | 3 | 1.39 | 0.69 | 0.58 |
| volatility_risk_premium | 5 | 1.44 | 0.72 | 0.60 |
| calendar_behavioural | 11 | 1.54 | 0.77 | 0.64 |
| trend_following | 13 | 1.57 | 0.78 | 0.65 |
| event_risk_premium | 32 | 1.70 | 0.90 | 0.84 |
| forecast_combination | 19 | 1.62 | 1.14 | 1.08 |
| rebalancing_flows (H004) | 10 | 1.56 | 1.19 | 1.13 |
| options_hedging | 17 | 1.81 | 1.44 | 1.38 |
| liquidity_provision | 67 | 2.67 | 2.30 | 2.24 |
| intraday_momentum | 19 | 2.75 | 2.38 | 2.32 |

(All 18 families are in `g9_bars.out.txt`.)

- The count alone moves the bar slowly. On 20 years of fund data it is 0.63 at 5 trials, 0.79 at 20 and 0.93 at 100.
- What closes a family is the spread of its trials' Sharpe ratios.
  - Mixing kinds of rule in one family widens it. Intraday rules, stock rules judged on 2 to 5 years, and daily fund
    rules judged on 29 years all sit in the same family. The short windows give noisy Sharpe ratios.
  - In liquidity_provision the trials run from -2.3 a year (S09, intraday) to +1.2 (D05, stocks). Their spread is about
    4 times what chance alone gives on 29 years, and that sets the bar for every later card in the family.
  - In rebalancing_flows the spread comes from H004 itself (+0.97) beside H029 (-0.24).
  - That is G9 working as written: it reads a wide spread as a sign of luck. It only ever makes G9 stricter, so it
    stays as it is.
- For scale, here are the Sharpe ratios that came closest before the lockbox. A bar above 1.0 is beyond anything the
  lab has seen pass.
  - H004 about 0.9 and H007 about 0.95, the two survivors.
  - H023 about 0.7, the card G9 alone stopped.

**5. Data a rule has never seen is harder still.**
- Six cards ever reached the held-back years: H004, H005 and H007 at the lockbox, and D06, D08 and D09 at the stock
  league's final.
- Four of the six failed there, and the two that passed (H004 and H007) weakened.
- R001 failed its one look at fresh stocks.

**Near misses.** This is not a list to test again.
- G9: H023 (0.945).
- Twins p 0.07 to 0.10: H003, H029, H035, H044, D05, D09, R001 and L02.

They all stay rejected. What they teach is that small edges sit right at the limits of the tests. The answer is to
stop spending trials on ideas the data cannot judge, not to try these again.

## Where the next effort has the best honest odds

**The base rate.**
- 2 of 75 ideas passed everything.
- 3 of the 41 cards judged by the gates passed the gates before the lockbox.

**1. Best: evidence from what already runs.**
- Live data after the model's cutoff is the only evidence that can confirm anything (tier T5), and it spends no trials.
- Six things run in shadow: H004, H007, D09, O01, O02 and the stack bot.
- Proof will be slow and may never come. If D09's edge is real, it needs about 9.5 years to reach t 2.
- But a weekly reading is cheap and honest when its stopping rules are written in advance (PLAN item 3).

**2. Next: new cards only where the data can judge them.**
- The two survivors share a profile:
  - someone is forced to trade at a known time;
  - little market exposure (betas 0.13 to 0.16);
  - hundreds of independent bets (234 and 313 trades);
  - 19 or more years of daily fund data.
- Two passes are far too few to call this a pattern. In all, the lab tested three forced-flow cards: H004, H007, and
  H029, which failed. So it is a hint, not a finding.
- The 12-11 sprint found that the forced flows testable on the lab's data are already spent, or would be rescues. The
  best untested one, buying pressure on dividend-payment days, needs historical payment dates.
- So a new card with fair odds probably needs a data decision first. That decision is yours, after finals.

**3. Poor odds. Stop spending trials on these:**
- more stock signals on the 2017 to 2021 window: the G9 bar is 1.27 or more, and 9 of the 12 stock failures were no
  better than their twins;
- intraday rules;
- stacks of public signals, and long-only calendar tilts (H041 to H044);
- any card in a family whose bar is above 1.0.

**4. What would change the odds. Each one is your decision.**
- **Longer stock history** would bring the stock G9 bar from 1.27 down toward 0.6. The comparison of 12-13 is in
  `~/Desktop/Claude/coinflip-lab/data-sources/`:
  - Sharadar costs about $299 a year and starts in 1998, but its licence limits what Claude may see.
  - CRSP through Berkeley is free, but academic-only, and AI use needs written approval.
- **Historical dividend payment dates** would open the best untested forced flow.
