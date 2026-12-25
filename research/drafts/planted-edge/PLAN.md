# Planted-edge test: how often do the gates turn a real edge away?

Written 2026-12-25, before any code for it existed. PAPER research on made-up prices. No real price is read, no try is
counted, no gate changes. The owner's yes of 2026-12-25: "Measuring missed edges. Write down the edge sizes and what
counts as a good or bad result before you run it. Report the result, but don't change any gate because of it."
`docs/MASTER-PROMPT.md` (section 8) asked for this test from the start, once a quarter, beside the noise test. It was
never built.

## The question

The noise test shows how often a rule with **no** edge gets through (at most 5% may). This test asks the opposite: a
rule really has an edge of a known size. How often do all the gates together let it through?

## What is made up

**The market.** One fund on the real exchange calendar, with round numbers close to US stocks: 6% a year above cash, 17%
a year of ups and downs, calm and wild stretches, fat tails, cash at 2%. The gates see 1993-02 to 2021-12 (28.9 years,
what most fund cards had). 2022-01 to 2026-12-24 is the made-up lockbox.

**The rules.** Four kinds, which cover how often the lab's 39 fund cards traded:

| Kind | Trades a year | Each trade lasts | In the market |
|---|---:|---|---:|
| Slow | 4 | 30 sessions | 48% |
| Monthly (like H004 and H007) | 12 | 5 sessions | 24% |
| Event day | 24 | 1 session | 10% |
| Weekly | 50 | 2 sessions | 40% |

Every trade is placed at random inside its own quarter, month, half-month or week.

**The edge.** An edge of 5% a year means: after its own trading costs, the rule earns 5 points a year more than you would
get for being in the fund that share of the time. The days it holds get more, the other days get less, and the fund's own
long-run return stays the same. The edge is steady for all 34 years, which is kinder than real life.

**Sizes: 2%, 5% and 10% a year,** plus 0% as a check on the test itself. At 0% nothing is planted: the rule has no skill
and still pays its costs, as in the noise test. (Made exact on 2026-12-25, before any code existed.)

**Everything else a card brings:**
- three neighbours, each with three quarters of the rule's trades and the rest placed again at random;
- a family of 10 tries (the middle of the past cards): its own four and six earlier ones without an edge;
- a source whose sample ended nine years before the lockbox (the middle again), for G6;
- a batch of four ideas for G10, the other three without an edge;
- G0 (no look-ahead) is true by construction, because no rule reads a price.

**The gates** are the lab's own functions, unchanged. The main answer uses gates v1 with the hurdle of 3 for a new idea,
because 29 of the 44 cards faced that. Two milder settings stand beside it: v1 with the hurdle of 2 for an idea already in
print, and v2.

**1,000 made-up markets for each kind,** the same ones for every size, seed 0. That puts a figure near 50% within about 3
points.

## What counts as good or bad

For one kind of rule and one size, the share that gets through every gate before the lockbox (G0 to G10):

| Share that gets through | Mark | Why this line |
|---|---|---|
| 80% or more | good | the usual standard for a test |
| 50% up to 80% | fair | 50% is the lab's own line since 2026-12-16 for spending a try |
| under 50% | bad | such an edge is turned away more often than it is let through |

For the gates as a whole, by the average of the four kinds:
- **Good:** at least 80% at 10% a year, and at least 50% at 5% a year.
- **Bad:** under 50% at 10% a year, or under 20% at 5% a year.
- **Mixed:** anything between.
- **No mark at 2% a year.** For the monthly rule that is only 1.3 times the noise left after 29 years, so a low figure there
  says more about the data than about the gates.

**The check on the test itself:** at 0% no more than 5% may get through, for any kind. If more do, the other figures are not
used until that is explained.

**Data or gates?** Beside each figure stands the share that passes the twin test (G3) alone, the most direct single question
the data can answer. If all gates together let through over 20 points less than that, the extra gates turn edges away, not
the data, and the report names them.

**Also shown, without a mark:** each gate's own pass share, how often one gate was the only one to fail, and how many of
those that got through then also pass the lockbox.

## Second question: would longer data help?

The review of 2026-12-24 put off a stock-history file ($299 a year) until this test says whether longer data would help. So
the same is done for two lengths of a stock rule, beside the monthly rule at two lengths:

| Row | Years before the lockbox |
|---|---:|
| Monthly rule on a stock fund | 28.9 |
| The same rule on a bond fund's history (from 2002-07) | 19.4 |
| A stock rule on what the lab has (2017 to 2021) | 5 |
| The same stock rule on a file from 1998 | 24 |

The stock rule always holds 20 large stocks. It moves with the made-up market and has 6% a year of ups and downs of its
own (about 28% for one stock, spread over 20). Its costs are 1.5% a year. Its twins are 500 books of 20 other stocks. G1
and G5 are read as the stock gates do (60 trades; two halves of the stretch).

**Longer stock history helps** if, at 5% a year, at least 20 points more get through with 24 years than with 5. **It would be
enough** if at least 50% get through.

## Is the answer only true for these made-up prices?

The monthly rule at 5% a year is run once more with plain bell-curve prices (no fat tails, no calm or wild stretches). If
the answer moves by more than 10 points, the report says that it depends on the model.

## My guess before running

At 10% a year most get through (over 80%), at 5% about half, at 2% about one in ten. A stock rule on five years: almost
none at 5%.

## Rules for the run

- While building, only 0% and 30% a year are tried, never the three sizes above.
- One official run. A mistake found later is fixed, logged, and run again under the same marks.
- Nothing is written but `research/reports/planted_edge.json` and `.md`. The ledger is not opened.
- Whatever the answer, no gate changes. It goes on the list of gate questions for after 4 January 2027.
