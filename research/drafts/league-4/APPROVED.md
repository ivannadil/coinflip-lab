# League 4 (the stock scanner): the owner's decisions

Paper trading only. Written 2026-11-29 at about 15:30 Pacific, before any league-4 research and before any stock
price was read for a rule. (The only stock prices read so far are the download's own checks of the symbol mapping.)

## The owner's words

Asked "Download minute prices for the stock scanner (all ~700 stocks, 15–18 GB)?", with the plan in
`docs/STOCK-SCANNER-PLAN.md`, the owner wrote:

> Let's do the top 200 only. Also, since we tried strategies and none of them worked out, how can we possibly
> create a more efficient, higher-volume bot other than the last 5 days?
>
> I would rather have something like us trying something out that has a very high chance of working, changing it,
> and not changing it slightly (because that would be overfitting), but seeing how that works and if that gives
> us a profit. Giving us the highest probability to gain a lot of profit and just using that as the bot.
>
> I just want something that's significantly better than a coin flip, which shouldn't be that hard. The biggest
> thing is to come up with new inspiration and maybe just do lots of research into what these stock experts are
> saying and these research papers. Try to come up with a unique idea and strategy based on that.

## What it decides

1. **The universe: the top 200.** Each month, the 200 S&P 500 members with the largest median dollar volume over
   the 60 sessions before the month, chosen with earlier data only (`qlab/data/stocks.py`). A stock that later
   left the index, was bought or failed is in the list for the months it qualified.
2. **The downloads this covers** (the plan's items 1 to 3, at the top-200 size):
   - the dated member list, github.com/fja05680/sp500 at commit a2430f2 (MIT licence). It is 5.5 MB, not the
     "about 1 MB" the plan said: the 28 KB start-and-end file in the same repository loses stocks that left the
     index and came back, so the full point-in-time file is used;
   - daily bars from Alpaca (data only) for all 753 membership spells that overlap 2016 to 2026-11-27, tiny;
   - minute bars from Alpaca for the monthly top 200, about 5 GB (37 GB were free);
   - a small sample of past quotes to measure what trading these stocks costs, as was done for the funds.
3. **Selling short: not decided.** The message does not answer it, so league 4 stays long-only (buy, then sell),
   as the lab has been from the start. Drafts may say how a short side would change them.
4. **The owner's method, in the lab's terms** ("trying something out that has a very high chance of working,
   changing it, and not changing it slightly"):
   - Start from the families with the best evidence that the effect still exists in large stocks after costs.
   - Every draft declares its baseline and at most four neighbours that change it *in kind* (a different signal,
     holding time, time of day or selection rule), all written before any run. No small steps in a setting.
   - After round 1 (2016-04 to 2019-12), each family may come back **once** as a *second try*: one new draft with
     one big change and the reason for it, written down before it is run. It is new trials, never a filter on the
     old rule. Because it was designed after reading round 1, round 1 is not evidence for it: it is judged on
     round 2 (2020-2021) and then the held-back final (2022 on).
   - "Just using that as the bot": the bot is whichever entrant clears every condition, the held-back final and
     the audit included. If none does, there is no bot, and the lab says so. Promotion still needs the owner's yes.
5. **Unchanged:** the gates and thresholds, the three stretches, the luck test across the field, cards (drafts)
   first, every run counted, the held-back stretch opened once, at most six new hypotheses a week, no push, no new
   scheduled job.

## Before the first round (added 2026-11-29, after the drafts and before any code or run for them)

- **Five drafts, D01 to D05,** by the mechanism analyst from the five literature notes; the lead's checks and calls are
  in the README's addendum.
- **The six-a-week rule.** This calendar week already passed six by far, each time on the owner's words (league 1,
  slates 2 and 3). League 4's five run on his message above, which asks the lab to "come up with a unique idea and
  strategy" from the research and see "if that gives us a profit". They are fewer than six, the slate stopped at five
  on purpose, and the owner's method asks for few ideas changed in big steps; but they are past the weekly limit, and
  the report says so.
- **Second tries** are counted per draft: at most one each, written down after round 1 and before it runs, judged on
  round 2 and the final only.

## Selling short: decided (2026-11-29, about 17:40 Pacific)

Asked "Should league 4's simulation be allowed to bet on falls (short selling)?", the owner answered:

> Stay buy-only

League 4 is long-only, as the lab has been from the start. A short side is not a second try either.
- **Signal-only counts** (`SIGNAL-COUNTS.md`, weights only, no returns): 18 of 19 runs are within half of the drafts'
  estimates or have none. D01 and D05 (and D01's ten-session and D05's one-session and ten-session neighbours) make
  six to seven times fewer entries than estimated, because 86 to 87% of their daily picks are stocks already held and
  due out that day, so the rule's own renewal keeps them (holding 35 to 49 sessions, mostly in high-beta stocks). Two
  independent implementations agree, so this is the rule as written. **They run as written**: changing them now
  would choose a rule from data. The builder's explanation (a beta fixed for the month lets a trending sector leak
  into the residual) is a candidate for those drafts' second tries, to be written after round 1.
- **D03's payer twin** (reported only, in its draft) is not built; round 1 reports the volatility-matched and the
  unmatched stock-swap twins only.

## After round 1: the opening-auction cost and the second tries (2026-11-29, evening)

Round 1 had no finalist; the one real edge (D04.n1, overnight winners over a year) beat its twins but lost money to
the opening-auction charge (`research/reports/league-4/round1-notes.md`). Asked "Measure what an opening-auction trade
really costs, then run the second tries on 2020–21?", the owner answered:

> Yes, both

What this covers, written before any 2020-2021 price is read for a rule:
1. **The opening-auction cost is measured** from a sample of past quotes (the stock spread sample's sessions, every
   key in that month's top 200): how far the official open lies from the midquote in the seconds after it. It
   replaces the 09:31 quoted half-spread for orders filled at the official open, for every rule, in conventions 1.3.
   Round 1 is not re-run or re-judged; its affected runs (D02.n2 and D04's three) are re-costed for information only.
2. **Second tries**, at most one per draft, each one new draft with one big change and the reason for it, never a
   filter on the old rule, written down and committed before any 2020-2021 result exists. They run in round 2
   (2020-2021) only; round 1 is not evidence for them. Each must pass round 2's conditions (look-ahead, money after
   costs, its matched twins at p 0.05 or less), make at least 300 trades in round 2, and, for a champion, round 2's
   field-wide luck test. Anything that holds up is audited before the held-back final (2022 on) is opened.

## The opening-auction charge: decided (2026-11-29, about 19:20 Pacific)

The measurement (2,285 opens, 2016-2021; `data/reference/sp500/open_auction_samples_stocks.csv`) found the official open a
median 9.8 bp away from the midquote of the next second, in both directions; the signed average was -1.1 bp (the open a
little below the market a second later: a small cost for a sale, a small gain for a purchase; standard error 0.5 bp).
The rule written into conventions 1.3 before measuring charged the absolute gap, noise included, which is higher than
the old 7.4-bp charge. Changing it after seeing the numbers was put to the owner with three choices (the same as the
close; the measured average by side; the rule as written). He chose:

> Same as the close (Recommended)

So from round 2 on, an order at the official open pays what an order in the closing auction pays: max(floor, the key's
mid-day `rest` half-spread) + 0.35 bp (conventions 1.4). Round 1 is not re-judged.

## A panel bug found after round 1, and what follows (2026-11-29, about 20:00 Pacific, before any re-run)

The builder found that the stock panel mixed raw 15-minute fund bars with Yahoo's split-adjusted daily fund prices.
Five sector funds (XLB, XLE, XLK, XLU, XLY) split 2-for-1 on 2025-12-05, so for 2016-2025 their bars sat at twice their
official open, and every residual against those funds came out near minus the beta (`ENGINE-NOTES.md` P15; XLF was off
by 1.231 before 2016-09-19). Seven round-1 runs read fund bars: D01, D01.n2, D01.n3, D01.n4, D05, D05.n2, D05.n3. The
other twelve never did. Decided before any re-run:
1. **Round 1 is re-run in full on the fixed code**, same drafts, data, costs (round 1's quoted-open charge) and twin
   seeds. Re-running after a bug fix is not a new trial (`docs/MASTER-PROMPT.md`, trial budget); the report says what
   was refreshed and why, and the twelve unaffected runs must come out the same. The first round-1 files are kept in
   `research/reports/league-4/round1-withdrawn/`.
2. **A second try exists to change a rule that failed round 1.** If, on the corrected round 1, the draft a second try
   answers is a finalist, that second try is withdrawn (not run), and the finalist itself goes to round 2. Otherwise the
   second try runs as committed. This touches D07 (answering D01), whose stated reason, D01's renewals, was the bug;
   its other reason (ranking by the raw residual tilts toward jumpy stocks) stands.
3. **Positions open when a scored stretch begins** (bought in the history before it) are left out of the scored
   stretch until they would have been sold, so every round starts flat. Round 1 had none; round 2's history ends with
   some.
- **After the re-run (2026-11-29, about 21:00):** no finalist; the twelve unaffected runs came out identical. D07 runs as
  committed (D01 is not a finalist). D05's second try, D09, is added: the README had given D05 none because "it shares
  D01's machinery and its result", which the bug made true and the fix made false. D09 is D05.n3's declared settings and
  nothing else, written before any 2020-2021 result exists, like D06.

## The owner's goal for the end of league 4 (2026-11-29, about 21:15 Pacific, while round 2 ran)

> Keep doing your thing. No rush, we have a lot of time. Take your time, do not rush anything, fill anything
> completely, and finish to completion.
>
> However, at the end, I would like a trading bot that takes all this stuff, all these rules, like the most profitable
> DO 1, DO 2, and DO 3. I don't know about that, but find the most profitable ones. It doesn't have to be one, maybe.
> Maybe a combination of multiple algorithms and stuff works, but I just want one bot that can run all by itself on
> every single trading day, make trades automatically, and put each trade into the Discord so I can see it.
>
> That's the goal by the end of all this research, so keep that in mind and create that at the end. At the end, make
> sure there are no bugs, glitches, or anything like that. I want it to run smoothly and perfectly every single day.

How the lab reads it (paper only, as always): finish the evidence path for league 4 (round 2, an independent audit of
anything that holds up, the one look at 2022 onward, a red-team memo), then build ONE bot that runs every trading day
from the rules that beat their coin-flip twins on years they were not designed from (combined if more than one), trades
in the lab's paper simulator next to a coin-flip control, and posts every decision and fill to Discord. "Most
profitable" is read as most profitable beyond what random stocks of the same riskiness would have made, because round 1
showed raw profit there came mostly from riskiness. The usual stages still apply: shadow first (decisions posted, no
fills) for at least ten sessions, then paper. Real money stays outside this project.

> Yes, perfect. Continue what you are doing. You're doing great. I understand if no bot survives at the end, that is
> fine. One thing I do want to make sure is that the one that comes at the end is not extremely overfitted to the past
> data. It needs to be able to take data and not be biased at all, just make the right trades and profit at a similar
> rate to what it is already.

How the lab holds to it: a rule enters the bot only if it held up on years it was not designed from (round 2, then the
one look at 2022 onward), after an independent audit; its expected profit is quoted from those years, not from round 1;
every trial stays counted, so the bar rises with each idea tried; and no setting is changed after a result (a changed
rule is a new trial that starts over on unseen years). "No bot" remains an acceptable answer.

## Round 2 and the final's conditions (2026-11-29, about 21:00 Pacific, before any 2022-2026 result)

Round 2 (2020-2021, `research/reports/league-4/round2.md`): D06, D08 and D09 held up (look-ahead ok, money after
costs, matched twins p 0.002, 0.036 and 0.032, at least 300 trades); D07 did not (p 0.20). The field-wide luck test
over round 2's four entrants did not pass (SPA p 0.075, deciding at 0.05), so **round 2 names no champion**, as written
above. As also written above, anything that held up is audited and then has the held-back final opened, once:

1. **Audit first.** An independent clean-room recomputation of each of D06, D08 and D09 on round 2, from its draft, the
   conventions page and the raw files only (no engine, rules or runner code). A difference that is not explained stops
   the final until it is.
2. **The final**, once per rule, never re-run: scored 2022-01-03 to 2026-11-27 (every session the lab has), history
   from 2016-01-04, starting flat, conventions 1.4 costs, 500 volatility-matched twins, the look-ahead test, double
   cost. A rule passes the final if it passes the look-ahead test, makes money after costs and at double cost, beats its
   matched twins with p at most 0.05, and makes at least 300 trades; and the field-wide luck test over the final's
   entrants (SPA p at most 0.05) is reported with it.
3. **What the final can and cannot do.** It cannot name a champion that round 2's rules did not allow. It adds evidence
   on nearly five more unseen years (part of it, from July 2026, after the model's knowledge cutoff). Whether a rule
   that passes it goes into the bot is put to the owner with all of it, round 2's failed luck test included, after a
   red-team memo.

## The t-hurdle: decided (2026-11-29, about 22:00 Pacific, before any 2022-2026 result)

The three round-2 audits (`research/audits/league4_D0{6,8,9}_round2_cleanroom.md`) matched the engine exactly and all
noted that each draft's own prediction asks for a net t-statistic at or above its `t_hurdle` (2.0 for D06 and D08,
3.0 for D09), which the league's conditions never tested; in round 2 the three scored 1.21, 1.67 and 1.23. Put to the
owner with three options (require it in the final; league rules only with t shown; stop because round 2 missed it),
he chose:

> Require it in the final (Recommended)

So the final's conditions gain one: **the Newey-West t-statistic of the rule's daily net excess returns over the
final's scored sessions must be at least the draft's own `t_hurdle`.** Everything else in the final's conditions is
unchanged. Round 2's verdicts stand as reported, with the t-statistics now shown.

## The owner's instruction for tonight (2026-11-29, about 22:35 Pacific)

> keep going, take your time, im going to bed so finish everything and push when you are done, the bot needs to be
> finalized and working perfectly before market open tomorrow on discord

What it covers: finish the evidence path (round 2 under 1.6 and its audits, the final, a red-team memo); build the
daily bot from the rules that pass the final (none, one or a combination), test it end to end, wire it into the
existing tick and Discord, and push the repository to GitHub when everything is done. Under the lab's stage rules the
bot starts in shadow: every trading day it decides on its own and posts each decision and its would-be fill to Discord,
with no orders; after ten clean sessions the owner's one yes moves it to paper. If no rule passes the final, there is no
bot, which the owner said is fine. Market open on Monday 2026-11-30 is 06:30 Pacific.

## If no rule passes the final (2026-11-29, about 22:55 Pacific, before the final was opened)

> if no ruleb passes, still upload the closest possible bot that j ust missed out slightly

Decided before the final, so that "closest" is not chosen from its results: if no rule passes the final, the bot runs
the single rule that met the most of the final's conditions (look-ahead, money after costs, money at double cost,
matched twins p at most 0.05, at least 300 trades, net t at least its own hurdle); ties go to the lower matched-twin
p-value, then to the higher ratio of net t to its hurdle. A rule that failed the look-ahead test is never eligible. It
runs in shadow exactly like a passing rule, but every Discord message and report names it **UNPROVEN** and lists the
conditions it failed. If one or more rules pass, the bot runs those (combined, with equal capital fractions) and no
unproven rule is added.
