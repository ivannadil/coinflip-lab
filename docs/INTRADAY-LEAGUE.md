# The league: a contest between intraday rules on past prices

Proposed 2026-11-29. **Not run.** It needs the owner's yes on the four points in "What needs your yes".
Everything is paper trading.

## What the owner asked for

"Bots that fight against each other from past data to find the BEST overall one that profits the most",
trading "a couple [of times] per hour, depending on the situation and looking at EVERY stock".

## The problem a contest has to solve

Put K rules through the same history and the best one looks good even if none has any edge. From the
standard formula (worked in `research/papers/2026-11-28-fair-contests-on-past-data.md` and coded in
`qlab/research/contest.py`), the best of K rules with **no edge at all** is expected to show this yearly
Sharpe ratio (return divided by risk; holding SPY from 1993 to 2021 scored 0.51):

| Rules in the contest | Over 4 years | Over 6 years | Over 10 years |
|---|---|---|---|
| 16 | 0.90 | 0.74 | 0.57 |
| 48 | 1.13 | 0.92 | 0.72 |
| 100 | 1.27 | 1.03 | 0.80 |
| 1,000 | 1.63 | 1.33 | 1.03 |

So "the winner made money with a Sharpe ratio of 1" means nothing by itself when 100 rules competed over six
years. The published record agrees: rules found by automatic search earned nothing afterwards, the backtests
of 888 crowd-built algorithms explained 1 to 2% of their later results, and in a 2023 study the recently
best rules did worse afterwards than simply holding the market.

A sound contest therefore does three things: it fixes every rule before the first run, it tests the winner
against what luck gives the best of that many rules, and it checks the survivors on years no rule has seen.

## The contest

**The entrants.** The 16 drafts in `research/drafts/league-1/` (list in its README): the owner's two VWAP
ideas, the best-known published day-trading rules, the gap, reversal, late-day, same-time-of-day and
relative-value families, and three "situation" rules with the condition fixed in advance. Rules the reading
rates dead are included on purpose, to show what does not work. Each has at most two pre-declared
neighbouring settings: 47 runs in all. Funds only (the lab's 21); single stocks come later (see below).

**The history, cut in three before anything runs.**

| Stretch | Years | Used for |
|---|---|---|
| Round 1 | 2016 to 2019 | every entrant runs; the table is ranked; finalists are picked by the rule below |
| Round 2 | 2020 to 2021 | finalists only, rules frozen; includes the 2020 crash |
| Final | 2022 onward | one look each, for whatever survives round 2; the months after June 2026 reported separately |

**The same starting line for everyone.** Rules need different amounts of history before they can trade (none
for some, about 57 sessions for one). So every entrant is scored on the same days: round 1 from 2016-04-01 (the
first 60 sessions of data are warm-up for all), and each later stretch with the 120 sessions before it given
to the rules as history but not scored. Twins are shuffled inside the scored days only.

**What every entrant is measured on,** after measured costs (and again at double cost): yearly return above
cash, Sharpe ratio, trades a day, yearly cost, win rate with average win and loss, worst fall, and its
coin-flip twins (the same holdings on shuffled days or times, or with the fund picked at random).

**Who goes through round 1.** A rule is a finalist only if all four hold on 2016 to 2019: it passes the
look-ahead test; it made money after costs; it still made money at double cost; and it beat its own
coin-flip twins (p at most 0.05). There is no quota: if nothing qualifies, nothing goes through.

**The test for luck across the whole field.** White's Reality Check and Hansen's SPA test on all the
entrants' daily results together. They answer one question: is the best rule better than the best of that
many lucky rules? Both are in `qlab/research/contest.py`, and on simulated rules with no edge they raise a
false alarm about 5 times in 100, as they should. A champion is named only if that test passes (p at most
0.05) in round 1 **and** the finalists hold up in round 2.

**A team, not a single champion.** If two or more rules reach round 2, the lab also scores their
equal-weight combination. In the forecasting studies the reading found, a plain average has usually beaten
the single best performer afterwards. The combination is what would go to the final.

**After the past-data contest: the arena.** Survivors, plus coin-flip bots, trade pretend money on live
prices. The arena cannot be quick: telling a true Sharpe ratio of 1 from zero takes about 2.7 years of daily
results, and about 8 years if 20 bots are watched at once; a Sharpe ratio of 2 takes about half a year. So
the arena is a slow confirmation and a monitor, not a second contest.

## The contest's tests, tried on rules with no skill (2026-11-29)

Before any real rule runs, the whole machinery was run on real SPY minute prices with rules that have no
information at all: they enter at random minutes and hold for a fixed time
(`research/reports/calibration/intraday-noise-2026-11-29.json`; 200 contests of 16 random rules for each
stretch, measured costs).

| | 2016 to 2019 | 2020 to 2021 |
|---|---|---|
| Average random rule, a year, after costs | -4.5% | -2.8% |
| What it paid in costs, a year | 5.5% | 5.2% |
| Sharpe ratio of the best of the 16, typical | 0.12 | 0.77 |
| Sharpe ratio of the best of the 16, luckiest 5% of contests | 0.46 | 1.33 |
| Contests where some random rule made money even at double cost | 1.5% | 84% |
| Contests where the Reality Check cried wolf (p at most 0.05) | 0.0% | 1.0% |
| Contests where the SPA test cried wolf | 0.0% | 0.5% |
| Random rules that "beat their coin-flip twins" (p at most 0.05) | 5.0% | 1.0% |

Two things follow. First, the tests behave: the twin test passes a no-skill rule about 5 times in 100, as
designed, and the field-wide tests almost never. Second, "it made money" proves nothing. In 2020 and 2021
SPY rose so much inside trading hours that in 84 contests out of 100 a rule picking its minutes at random
made money even with costs doubled, and the luckiest looked like a Sharpe ratio above 1.3. That is why a
rule goes through only if it also beats its own coin-flip twins, and why round 2 is not judged on profit.

## What the engine can and cannot do (version 1.3)

- One-minute bars for the 21 funds from 2016-01-04, checked against the daily bars (all agree; see
  `qlab minute check`). Costs come from measured bid-ask spreads sampled from past quotes, by fund, year and
  time of day (`data/reference/half_spread_bps.json`).
- Long-only, flat by the close, market orders filled at the first price of the minute after the decision.
  No stop orders, no opening or closing auction, no quotes inside the simulation.
- The engine and its rules were written by one agent and tested by another from the written specification
  alone (`research/CONVENTIONS-INTRADAY.md`); a third agent compared it with its own implementation on
  1,500 random cases.

## "Every stock"

Not in this first league. The reading (`research/papers/2026-11-28-universe-and-costs-for-many-stocks.md`)
found that a stock list free of hindsight needs dated lists of past index members (free ones exist for the
S&P 500, with known gaps), that bars for delisted companies are partly missing, and that using today's
members inflates returns by up to 8% a year. Spreads for single stocks are several times wider than SPY's.
A second league on stocks is possible after this one: about 500 symbols, ranked by trailing dollar volume,
which means a download of roughly 25 GB and a different memory layout in the engine.

## What needs your yes

1. **Run more than six new ideas in one week.** The lab's rule is at most six new hypotheses a week. The
   league enters 16 at once. The protection the rule gives (not fooling ourselves by trying many things) is
   replaced here by the field-wide luck test.
2. **A history rule for intraday ideas.** Gate G1 asks for ten years before the lockbox; minute data gives
   six (2016 to 2021). Proposed for intraday rules: at least 300 trades and the three-stretch design above
   instead of ten years. A fresh noise test of the intraday gates comes with it (results below once run).
3. **The three stretches above** as the intraday evidence slices (round 1, round 2, final).
4. **The arena** as a new stage for survivors, on the lab's own simulator, with coin-flip bots beside them.
   It needs the Mac awake from 06:30 to 13:00 Pacific on trading days, and a new background job, which
   needs its own yes when it is ready.

## What to expect

From the reading, the honest forecast is that few or none of the 16 reach round 2. Gross edges at these
horizons are about the size of one trade's cost, and the best-known rules were published with costs set near
zero. A contest that ends with "nothing beat its coin-flip twins after real costs" is a result: it says what
not to spend time on, and it costs nothing.
