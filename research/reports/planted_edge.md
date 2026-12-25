# The planted-edge test

PAPER research on made-up prices. Run 2026-12-25T20:05 UTC, 1,000 made-up markets for each kind of rule, seed 0, code 15136fe. Plan, sizes and marks: `research/drafts/planted-edge/PLAN.md`, committed first. No real price was read, no try was counted, no gate was changed.

## How often a real edge gets through

Share that passes every gate before the lockbox (G0 to G10), gates v1, a new idea (hurdle 3). In brackets: the share that passes the twin test (G3) alone. The made-up fund itself earns 6% a year above cash, with ups and downs of 17% a year; how much hangs on that stands further down.

| Kind of rule | Trades a year | In the market | No edge | 2% a year | 5% a year | 10% a year |
|---|---:|---:|---:|---:|---:|---:|
| Slow | 4 | 48% | 1% (6%) | 9% (38%) | 49% bad (94%) | 85% good (100%) |
| Monthly | 12 | 24% | 0% (4%) | 6% (55%) | 46% bad (98%) | 93% good (100%) |
| Event day | 24 | 10% | 0% (5%) | 2% (90%) | 47% bad (100%) | 99% good (100%) |
| Weekly | 50 | 41% | 0% (4%) | 6% (72%) | 32% bad (99%) | 75% fair (100%) |
| **Average** | | | **0.3%** | **5.7%** | **43.3%** | **88.0%** |

Marks: good from 80%, fair from 50%, bad below; none at 2% a year, where a low figure says more about the data than about the gates. With 1,000 markets a figure near 50% is right within about 3 points, the average of the four within about 1.6.

**The check on the test itself:** without an edge at most 5% may get through: ok.

**The gates as a whole: mixed.** Good needs an average of 80% at 10% a year (it is 88.0%) and of 50% at 5% a year (it is 43.3%). Gates v1, an idea already in print (hurdle 2): mixed (88.0% and 43.4%). Gates v2: mixed (88.0% and 43.6%).

## The same under the milder settings

The average of the four kinds.

| Setting | No edge | 2% a year | 5% a year | 10% a year |
|---|---:|---:|---:|---:|
| gates v1, a new idea (hurdle 3) | 0.3% | 5.7% | 43.3% | 88.0% |
| gates v1, an idea already in print (hurdle 2) | 0.3% | 5.8% | 43.4% | 88.0% |
| gates v2 | 0.3% | 7.1% | 43.6% | 88.0% |

## Which gate turns them away

Share that passes each gate, all four kinds together (gates v1, a new idea (hurdle 3)). In brackets: how often it was the only gate failed.

| Gate | No edge | 2% a year | 5% a year | 10% a year |
|---|---:|---:|---:|---:|
| G1 enough history | 100% (0%) | 100% (0%) | 100% (0%) | 100% (0%) |
| G2 positive after costs, beyond chance | 1% (0%) | 25% (0%) | 83% (0%) | 100% (0%) |
| G3 beats its coin-flip twins | 5% (0%) | 64% (0%) | 98% (0%) | 100% (0%) |
| G4 survives doubled costs | 54% (0%) | 97% (0%) | 100% (0%) | 100% (0%) |
| G5 stable through time | 21% (0%) | 76% (0%) | 97% (0%) | 100% (0%) |
| G6 holds after the source's sample | 62% (0%) | 91% (0%) | 98% (0%) | 100% (0%) |
| G7 neighbours agree | 52% (0%) | 90% (0%) | 99% (0%) | 100% (0%) |
| G8 more than a stake in the market | 1% (0%) | 33% (1%) | 93% (0%) | 100% (0%) |
| G9 corrected for the number of tries | 1% (0%) | 9% (13%) | 44% (37%) | 88% (12%) |
| G10 corrected for the batch | 3% (0%) | 55% (0%) | 97% (0%) | 100% (0%) |

**Data or gates?** The twin test alone is the most direct question the data can answer. Where all gates together let through over 20 points less than it, the extra gates turn the edge away, not the data.
- At 2% a year: slow (29 points), monthly (48 points), event day (88 points), weekly (67 points). The gate passed least: G9.
- At 5% a year: slow (45 points), monthly (52 points), event day (53 points), weekly (68 points). The gate passed least: G9.
- At 10% a year: weekly (25 points). The gate passed least: G9.

It is never the gates alone: more years of data carry more through the same gates (the table on longer data, below).

**A closer look at G9 (added after the first run, not in the plan).** G9 asks whether a result beats the best of ten lucky tries. It reads how far luck can carry a try from the spread of the family's results, and the card's own four tries are part of that spread. So a rule that really works raises its own bar. The six earlier tries raise it too: the last row is a card that is the first of its family.

| Share that passes G9 | No edge | 2% a year | 5% a year | 10% a year |
|---|---:|---:|---:|---:|
| As it is | 1% | 9% | 44% | 88% |
| If the spread left out the card's own tries | 1% | 17% | 78% | 100% |
| If the card had no earlier tries | 3% | 36% | 89% | 100% |

That is a question for the owner, not a change, and no reason to reopen a rejected card.

## And then the lockbox

Of those that got through the gates, the share that also passes its one look at 2022 to 2026 (all four kinds).

| | 2% a year | 5% a year | 10% a year |
|---|---:|---:|---:|
| gates v1, a new idea (hurdle 3) | 70% of 229 | 91% of 1,733 | 96% of 3,519 |
| gates v1, an idea already in print (hurdle 2) | 70% of 231 | 91% of 1,734 | 96% of 3,519 |
| gates v2 | 71% of 285 | 91% of 1,744 | 96% of 3,519 |

## Would longer data help?

Share through every gate before the lockbox, gates v1, a new idea (hurdle 3); in brackets with gates v2.

| Row | Years | No edge | 2% a year | 5% a year | 10% a year |
|---|---:|---:|---:|---:|---:|
| Monthly rule on a stock fund | 28.9 | 0% (0%) | 6% (7%) | 46% (46%) | 93% (93%) |
| The same rule on a bond fund's history | 19.4 | 0% (0%) | 3% (3%) | 27% (27%) | 78% (78%) |
| Stock rule on what the lab has (2017 to 2021) | 5 | 0% (0%) | 0% (0%) | 2% (2%) | 7% (8%) |
| The same stock rule on a file from 1998 | 24 | 0% (0%) | 10% (16%) | 43% (43%) | 74% (74%) |

**Longer stock history helps** at 5% a year: 2% get through with 5 years, 43% with 24. Even so, it would not be enough (the line is 50%). The rows on a file from 1998 assume a ruling the lab does not have: its stock G5 covers cards that start in 2016 or 2017, so under today's gates none of them would get through.

## Does it depend on the made-up prices?

With plain bell-curve prices the monthly rule at 5% a year moves by -3 points. That is within 10, so the answer does not hang on fat tails or on calm and wild stretches.

**It does hang on how well the fund itself does (added after the review, not in the plan).** G2 and G9 score all that a rule earns above cash, the fund's own rise included. The average of the four kinds at 5% a year, on the same markets:

| The fund's own return a year above cash | 0% | 3% | 6% (used above) | 9% |
|---|---:|---:|---:|---:|
| Through every gate | 7.9% | 21.4% | 43.3% | 67.5% |

## What this does not say

- The planted edges are steady for 34 years. Real ones fade, so real chances are lower.
- The results of the lab's real families are often spread wider than those of made-up families without a working rule, which raises G9's bar further.
- The rule, its neighbours, its family and its batch are round numbers from the lab's past cards, not a forecast for one idea. `qlab power CARD` does that.
- No gate changes because of this page. A change needs the owner's yes, a log note and a fresh noise test.
