# Research log

Dated decisions and findings, newest at the bottom. Numbers always carry their evidence tier
(T2 = our backtest before the lockbox, T3 = after the source paper's sample, T4 = the one lockbox look,
T5 = after the model's knowledge cutoff or live paper trading).

## 2026-11-21: lab set up, first batch registered

- **Evidence slices fixed before any research** (in `qlab/config.py`): development to 2015-12-31, validation
  2016-01-01 to 2021-12-31, lockbox from 2022-01-01. The model that wrote these hypotheses has training data
  to about 2026-06-30, so results after that date are reported on their own line.
- **Data:** daily bars for 21 ETFs from Yahoo (yfinance), VIX from Cboe, T-bill yield from Yahoo `^IRX`.
  All 21 ETF series passed the quality checks (one zero-volume bar in XLI). Stooq no longer serves CSV to
  scripts and FRED's CSV endpoint failed from this machine today, so there is **no second source**
  cross-checking prices yet. That is a known limitation of every number below.
- **FOMC dates** were built from federalreserve.gov pages (286 rows, 271 scheduled). Only scheduled meetings
  are used. Notes on judgement calls are in `data/reference/fomc_dates.README.md`.
- **Disclosure: five smoke runs came before registration.** While checking that the engine ran, I ran five
  rules once each on pre-lockbox data and saw the results before the cards existed: overnight SPY, turn of
  month SPY, dip-buy SPY, the rebalancing-flow rule, and FOMC day SPY. Their cards (H001, H003, H004, H005,
  H008) use exactly the parameters of those runs, and each run is counted as a trial (`prior_trials: 1`).
  The other seven testable cards were written before any run.
- **Costs assumed:** 1.5 basis points per side on every auction trade (0.5 spread + 1.0 slippage), although
  auction orders pay no spread. Idle cash earns the T-bill rate and all results are in excess of it.
- **Batch 1:** 16 cards. 12 testable now with daily bars; H013 to H015 wait for data; H016 (Halloween) is
  not tested because one decision a year cannot be told apart from luck.

## 2026-11-21: batch 1 results

All figures are net of 1.5 bps a side and in excess of the T-bill rate. "Pre-lockbox" is tier T2/T3
(our backtest, data to 2021-12-31). "Lockbox" is tier T4 (2022-01-03 to 2026-11-20, one look each).

| Id | Idea | Pre-lockbox | Decided by | Lockbox |
|---|---|---|---|---|
| H001 | SPY overnight only | +0.9%/yr, Sharpe 0.08, t 0.5 | REJECTED: G2, G4, G5, G7, G8, G9 | not opened |
| H002 | SPY overnight after a down day | +0.8%/yr, t 0.6 | REJECTED: G2, G3, G4, G5, G8, G9 | not opened |
| H003 | Turn of the month, SPY | +3.2%/yr, Sharpe 0.40, t 2.3 | REJECTED: G3 (twins p 0.085), G8, G9 | not opened |
| H004 | Month-end rebalancing flow, SPY vs IEF | +6.5%/yr, Sharpe 0.84, t 3.8, twins p 0.002 | passed G0 to G10 | **PASSED:** +4.9%/yr, Sharpe 0.75, t 1.9, beat 86% of twins |
| H005 | FOMC announcement day, SPY | +1.8%/yr, Sharpe 0.57, t 3.1 | passed G0 to G10 | **REJECTED:** -0.2%/yr, beat 48% of twins |
| H006 | FOMC day when VIX is high | +1.2%/yr, t 2.3 | REJECTED: G2 (new idea needs t 3), G8, G9 | not opened |
| H007 | TLT, last three sessions of the month | +4.4%/yr, Sharpe 0.89, t 4.2 | passed G0 to G10 | **PASSED, weakly:** +1.0%/yr, Sharpe 0.19, t 0.4, beat 90% of twins |
| H008 | Buy SPY after a sharp 3-day fall | +2.8%/yr, Sharpe 0.28, t 1.9 | REJECTED: G2 (needs t 3), G8, G9 | not opened |
| H009 | Strongest sectors before month-end | +1.0%/yr, t 0.6 | REJECTED: G2, G5, G7, G8, G9 | not opened |
| H010 | Option-expiration week, SPY | +2.2%/yr, t 1.4 | REJECTED: G2, G3, G5, G8, G9 | not opened |
| H011 | Day before a holiday, SPY | +0.4%/yr, t 0.8 | REJECTED: G2, G3, G5, G8, G9 | not opened |
| H012 | Gold overnight only | +0.4%/yr, t 0.2 | REJECTED: G2, G4, G5, G8, G9 | not opened |

What this says, plainly:
- **Ten of twelve ideas are dead**, nine before the lockbox and one in it. That is the expected outcome.
- **The overnight effect is real before costs and worthless after them.** SPY nights averaged 4.2 bps against
  0.5 bps for days (paired p = 0.011), but two auction trades a day plus the interest cash would have earned
  leave a Sharpe ratio of 0.08. The pipeline said no to a famous effect, as it should.
- **FOMC day (H005) is the lesson of the batch.** It passed every pre-lockbox gate with t = 3.1, and was flat
  to negative in the lockbox. Its own validation slice (2016 to 2021: +0.1%/yr) was the warning. A backtest
  earned it a forward look; the forward look said no.
- **H004 held up**: positive in each full lockbox year (2022 +5.6%, 2023 +7.9%, 2024 +5.4%, 2025 +5.9%) and
  +4.0%/yr in the period after the source paper's sample ended (April 2023 on), which nobody had tested.
  Its t-statistic in the lockbox alone is 1.9: consistent with a real effect, not proof of one.
- **H007 passed its gates but shrank** from +4.4% to +1.0% a year. It beat 90% of its twins only because
  TLT itself fell hard in 2022 and 2023. Treat it as the weaker of the two.
- **After the model's knowledge cutoff** (July to November 2026) both survivors are negative, on 6 and 4
  trades. Far too few to mean anything; it is the start of the only fully clean record.
- Noise calibration: 1 of 200 strategies with no edge passed gates G1 to G5 and G8 (0.5%; limit 5%). A first
  run showed 5%, traced to the noise generator clustering its windows at month-end, where real effects live.
- Trials recorded: 54. Lockbox looks used: 3 (H004, H005, H007). They cannot be used again.

Independent audit (before the lockbox was opened): a clean-room replication from the cards and raw data
matched H001, H003, H005 and H007. H004 differed (t 3.51 against 3.83) because one sentence on the card
allowed two readings; see `research/hypotheses/errata/H004-erratum-1.md`. The other reading is counted as a
trial. The audit also found that the one-year drawdown ranges had been resampled from the first year only
(a bug, fixed; no gate used that number) and that "exposure" needed a definition (now in CONVENTIONS.md).

Second source: Yahoo's raw closes agree with nasdaq.com within 0.1% on at least 99.96% of days for SPY, IEF
and TLT over 2016-11-28 to 2026-11-20. Opens disagree more often for SPY (0.6% of days, up to 0.8%); both
survivors trade only at closes. Yahoo's dividend adjustment has no second source.

## 2026-11-21: red team, promotion to shadow, and a watch flag

**Red team (independent agent, pre-lockbox data only): both survivors are WEAKENED, neither BROKEN.**
Memos: `research/audits/H004-redteam.md`, `H007-redteam.md`.

- **H004.** Costs are not the problem (it breaks even near 22 bps a side) and a stale signal barely hurts.
  The problems: 74% of the profit comes from the SPY days, and 45% from one session, the fourth-to-last of
  the month, on which SPY has averaged +26 bps (t 2.9) with no signal at all. The bond side shows no price
  push: IEF earned 5.4 bps on the days the signal picked it against 4.8 bps on every month-end window day.
  It beats "always hold IEF in the last five sessions" by 4.0 points a year (paired t 2.2). The top ten
  months, mostly crash rebounds, are 52% of the profit. Filling at the next open leaves 4.4% a year.
- **H007.** 63.5% of the profit comes from the single month-end session; without it the rule makes 1.6% a
  year (t 1.9). Exiting one auction late leaves 2.3%. Rising-yield years made 2.5% against 5.8% in
  falling-yield years. In its favour: month-end ranks first of 19 window positions, and there was no decay
  before the lockbox.
- **Are they one bet?** Daily correlation is -0.04 overall, but on the 440 sessions where H004 holds IEF it
  is 0.92 with H007, and in 70% of months both are long Treasuries over the last three sessions. In effect
  H004 is H007's bond drift in a shorter bond plus a separate SPY month-end rebound bet.

**Promotion.** Both went to SHADOW (decisions logged, no orders) with a coin-flip control bot each:
H004 at 20% of virtual capital (halve at a 10.2% drawdown, suspend at 13.0%), H007 at 10% because it is the
weaker result and overlaps H004's bond days (halve at 7.0%, suspend at 9.9%). The limits are the 95th and
99th percentiles of one-year drawdowns resampled from each bot's own pre-lockbox history.

**H007 starts on watch.** `qlab monitor --since 2026-06-30` (the stretch after the model's knowledge
cutoff; the same slice the lockbox report already showed) puts H007 at -5.2% over 101 sessions, below the
5th percentile (-3.1%) of same-length windows in its own history and ahead of only 2% of its time-shifted
twins. Four trades. H004 over the same stretch is -1.9%, inside its range (-4.0% to +10.5%). By the lab's
rules H007 may not move from shadow to paper until a written review clears this flag.

**Replay.** With the real bot list, sessions 2026-10-22 to 2026-11-04 ran through all four daily phases in
the sandbox: 40 of 40 phases completed, and every decision matched when recomputed on final data.

**New reference data.** `data/reference/macro_release_dates.csv`: CPI and Employment Situation release
dates from the BLS archive, February 1994 to November 2026, 393 rows each, with a `scheduled` flag
(0 for 13 delayed releases, unknown for 72 early rows). This unblocks H013 for the next sprint.

**Leads that came out of this batch (not tested; each needs its own card, and a t of 3 because they were
noticed in data):**
- SPY on the fourth-to-last session of the month, on its own. Fits the payment-cycle literature (selling
  ahead of month-end ends around then) and the 2024 move to next-day settlement.
- H004's stock side and bond side as separate hypotheses.

**Proposal for the owner (not applied): a gate that would have stopped H005 before the lockbox.** H005
passed G5 with a validation-period mean of +0.1% a year against +2.3% in development. Requiring the
validation mean to be at least 30% of the development mean would have rejected it, and would not have
changed any other verdict in this batch. Changing a gate needs your say-so and a fresh noise test.

## 2026-11-28: second batch (mean reversion, a trend sleeve, report days): six tested, none passed

**Why this batch.** The owner asked for it on 2026-11-28. The two shadow bots trade only in the last five
sessions of a month, and he wants rules that trade all month. He proposed mean reversion: with Bollinger
Bands and channels, "if the stock's price goes out of the range, it comes back eventually". He also named
VWAP, and hoped for win rates "in the high 90s".

**The scheduled sprint did not finish.** Its first real run started at 10:22 Pacific. It committed three
strategy classes (e0a6cb5: one-sided rebalancing flow, macro release day, monthly trend) and then lost its
connection at 12:50, because the Mac had gone to sleep on battery (`pmset -g log`: asleep with short wakes
from before 12:07). It wrote no card, ran nothing and wrote nothing up. This batch was run the same evening
in a session the owner was watching.

**Reading (two scouts, notes in `research/papers/2026-11-28-*.md`).** Most sources were read from abstract or
index pages only; the notes say which.
- Index level: Baltussen, van Bekkum and Da (JFE 2019) find day-to-day dependence in index returns turned
  negative in the 2000s. Their data end in 2016; no later test of its direction was found. A 2026 preprint
  says SPY's lag-1 effect is about the size of moves, not their direction.
- Band and range rules on US indices: not significant after data-snooping corrections and costs. Bollinger
  Bands themselves have two short letters and practitioner backtests. The famous academic "range" rule
  (Brock, Lakonishok and LeBaron) buys breakouts, the opposite of a fade.
- Across sectors and countries, a one-month move tends to continue. Reversal lives inside industries, in
  single stocks, which the lab cannot test yet.
- Volume-conditioned reversal is contested, and ETF volume is not market volume.
- VWAP: no peer-reviewed evidence of reversion to VWAP was found; it needs minute bars. Parked.
- Win rate: documented cases of many small wins and rare large losses (the XIV note fell 84% on 2018-02-05
  and was terminated; a 70%-win ETF rule whose worst trade was -13.4%).

**Cards, committed before any run (a644cb3, a10c599).** Five new cards this week, one slot unused.
- H017: the owner's rule on SPY. Buy a close below the lower band (20 sessions, 2 standard deviations), sell
  the first close at or above the middle line. No stop, no time limit.
- H018: the same rule on each of the nine sector funds, at most one third of capital per sector. Twin: the
  sector labels shuffled.
- H019: own SPY for the next session when 4, 3, 2, 1 times its last four daily returns sum to less than
  zero (the long leg of index serial dependence). Hurdle 2.0, as a replication.
- H020: own SPY from the next open to the next close after a down day on volume above 1.5 times its 20-day
  median. Twin: other down days of the same year.
- H022: a slow trend sleeve. Each of SPY, EFA, EEM, IEF and GLD is held only while above its ten-month
  average. Written by the lead; the lab's reference for a rule that is in the market all month.
- H013 (registered 2026-11-21): own SPY into CPI and payrolls releases. Made runnable now that the release
  calendar exists; hurdle kept at the registered 3.0.
H017 to H020 were written by the mechanism analyst from the notes, without seeing any result.

**Code and checks (6006d53, f60060f).** Five new classes; no existing class changed, and every listed bot
still says `rules unchanged since promotion`. The behaviour tests for the four mean-reversion classes (33
cases) were written by a separate agent from the cards alone, without seeing the code; that agent also built
76 deliberately wrong variants and each failed at least one test. 180 tests pass. After the run, a
plain-pandas re-computation of H017 and H019 from the cards and `CONVENTIONS.md` matched the reports (mean,
volatility, trade count, win rate).

**Results (T2/T3: backtest to 2021-12-31, after costs, in excess of T-bills; one batch of six).**

| Id | Rule | Mean a year | Sharpe | t | Winners | Twins p | Alpha t | Deflated Sharpe | Failed |
|---|---|---|---|---|---|---|---|---|---|
| H017 | Band rule, SPY | +4.58% | 0.37 | 2.33 | 76% of 127 | 0.003 | 0.17 | 0.653 | G2, G8, G9 |
| H018 | Band rule, nine sectors | +5.82% | 0.37 | 1.98 | 72% of 892 | 0.114 | 0.37 | 0.505 | G2, G3, G8, G9, G10 |
| H019 | After falling days, SPY | +7.74% | 0.53 | 3.54 | 70% of 953 | 0.002 | 1.25 | 0.845 | G8, G9 |
| H020 | After a high-volume fall | +0.26% | 0.04 | 0.26 | 54% of 632 | 0.26 | -0.90 | 0.041 | G2 to G5, G8, G9, G10 |
| H022 | Slow trend, five funds | +5.24% | 0.60 | 2.81 | 42% of 74 | 0.36 | 1.44 | 0.924 | G3, G8, G9, G10 |
| H013 | CPI and payrolls days | +1.49% | 0.26 | 1.39 | 57% of 652 | 0.10 | 0.56 | 0.363 | G2, G3, G5, G7, G8, G9, G10 |

For scale: holding SPY the whole time over 1993 to 2021 earned +9.58% a year above T-bills at a Sharpe
ratio of 0.51.

**What it says.**
- **The band rule (H017) made money and beat its coin-flip twins, and still has no edge by the lab's
  standard.** The sessions after a close below the band did pay more than other stretches of SPY (average
  twin +1.65% a year against +4.56%). But the alpha against simply holding SPY is +0.30% a year (t 0.17):
  the profit is what SPY's own risk on those volatile days explains. Its Sharpe ratio (0.37) is lower than
  SPY's. Worst drawdown 40%.
- **"It comes back" is true and not enough.** 76% of trades won (average +2.5%); the losers averaged -3.9%.
  All 9 trades that lasted more than 20 sessions lost money (average -9.6%): the price met the middle line
  only because the line fell to meet it. The worst: bought 2008-09-04, sold 2008-10-30, -22.0%; then
  2020-02-25 to 2020-04-06, -14.9%. The five worst trades cancel the best nine winners.
- **H017 is largely the bet H008 already lost.** 95 of its 127 entries (75%) fall within three sessions of an
  H008 signal.
- **On sectors (H018) the sector that broke its band did not reliably beat another sector held on the same
  days** (p = 0.11; average twin +5.02% a year against +5.80%). That fits the literature, which finds
  sector moves continue.
- **H019 is the near miss.** It passed nine of the eleven gates: t 3.54, twins p 0.002, both periods positive, +10.4% a
  year after the paper's sample (2017 to 2021), every neighbour positive, and it survives doubled costs. It
  failed G8 (alpha +1.96% a year, t 1.25, beta 0.60 while in the market 41% of the time) and G9 (deflated
  Sharpe 0.845 with 18 trials in the family). In plain words: SPY has paid more after falling days, but
  those are riskier days, and the extra over holding SPY is too small to tell from luck. It is REJECTED and
  is not to be rescued with a filter.
- **Volume (H020) added nothing**, and the day segment after such a fall lost money once costs doubled.
- **The trend sleeve (H022) had the best Sharpe ratio of the batch (0.60) with the lowest win rate (42%)**
  and the smallest worst drawdown (14.5%). It did not beat its time-shifted twins (p = 0.36): its return is
  mostly from holding the five funds most of the time.
- **Report days (H013):** +1.49% a year, t 1.39, and almost nothing after 2009 (+0.40% a year).

**Win rate against result, in this batch.** Highest win rate: H017, 76%, Sharpe 0.37, worst drawdown 40%.
Lowest: H022, 42%, Sharpe 0.60, worst drawdown 14.5%.

**Where this leaves the owner's question.** Rules that trade all month exist and were tested (H019 is in the
market 41% of sessions, H022 about two thirds of the time). None is distinguishable from holding the funds
it trades. Where the literature says short-horizon reversal is strongest, inside the day and in single
stocks (H014, and anything about VWAP), the lab has no data yet: that needs minute bars.

**Process notes.**
- The look-ahead test has a gap for near-close rules: it never scrambles the decision day's high, low or
  volume, although only the closing price has a live stand-in. None of today's cards reads those fields
  near the close (H020 is strict). Closing the gap changes gate G0, so it is listed under "Needs you".
- Wording the independent test writer found loose, none of it reached by real data: H019 says "before the
  fifth session" where the first session that can be held is the sixth; H017's missing-close rule freezes
  the state for 20 sessions; H020 does not say which median (the usual one was used), nor whether a signal
  on the final session counts (it does not). Cards are not edited after a run.
- Custom twins number 500, the runner's standard (the analyst's draft said 2,000).
- Trials recorded: 79 before the lockbox (25 added today; `liquidity_provision` now has 22). Lockbox looks
  used: 3, unchanged. Nothing was promoted.

## 2026-11-28 (late evening): the owner's new goal, the reading on trading often, and an intraday plan

**The goal.** After the batch above the owner wrote: "my ideal bot is something that makes a LOT of trades per
day, very high volume, and still profits a lot, the most amount we can, everyday", that the band rule was
"just ideas", and to "do lots more research and only if needed and if its helpful, create multiple bots that
fight it out to create the best one". No test was run for this; the lab has daily bars only.

**Reading (three scouts; notes in `research/papers/2026-11-28-*.md`, mostly from abstract pages).**
- Who profits from very many trades a day: market-making firms that earn about the spread per trade and win
  about half of them (Virtu: one losing day in 1,238, per its 2014 filing), on speed measured in millionths
  of a second. Individuals: fewer than 1% reliably profitable in Taiwan, 97% of persistent Brazilian day
  traders lost, 35.8% profitable at one US firm.
- Cost: about 0.4 basis points a round trip in SPY before slippage (0.2 spread, 0.2 SEC fee on the sale), so
  N round trips a day cost N x 252 x that a year. Ten a day at 0.5 basis points is 12.6% a year.
- Intraday rules: gross edges of about 0.1 to 2 basis points a trade at 1 to 60 minutes, the same size as
  costs. The famous day-trading papers assumed costs near zero. No rule that trades several times a day in
  index products has independent evidence of surviving realistic costs.
- Best-of-many contests on past data do not carry forward (genetic rules, Quantopian, the M6 contest).
- Data: Alpaca's free plan gives one-minute all-exchange bars since 2016 and real-time IEX prices; a
  paper-only account needs an email. The pattern-day-trader rule ended on 2026-06-04.

**Plan.** `docs/INTRADAY-PLAN.md`: minute data (the owner's keys first), an intraday engine with a cost per
trade, a first intraday batch, and an "arena": a separate paper book where fixed-rule intraday bots and
coin-flip bots trade live prices side by side and are judged only on new data. It names four decisions that
need the owner's yes, the first being that gate G1 (ten years of history) cannot be met with data from 2016.
Nothing is built.

## 2026-11-29 (overnight): minute data, measured costs, an intraday engine, and a contest prepared but not run

**Instructions.** The owner stored Alpaca paper keys and said "Yes, build it", asked for bots that "fight
against each other from past data to find the BEST overall one", "a couple [of trades] per hour ... looking
at EVERY stock", "do deep research", then "im letting it run overnight ... make sure theres no mistakes or
bugs", then asked for research on "the best software ... to place and do the trades on".

**Data.** 22,322,055 one-minute bars for the 21 funds, 2016-01-04 to 2026-11-27 (Alpaca, all-exchange feed,
raw prices; `qlab minute download`). `qlab minute check` compares them with the Yahoo daily bars after
undoing splits: all agree; IEF and SHY are flagged only for minutes without trades. Five sector funds split
2-for-1 on 2025-12-05. Spreads were measured from 7,392 ten-second windows of historical quotes
(`data/reference/spread_samples.README.md`): SPY's half-spread is 0.24 bp in 2016 and 0.13 bp in 2026;
sector funds 0.4 to 2.2 bp and wider at 09:31.

**Reading (five more notes, `research/papers/2026-11-28-*` and `2026-11-29-*`).** Scanning many stocks,
half-hour horizons, fair contests, a stock universe and its costs, brokers and software. Across all of
them: gross intraday edges are about the size of one trade's cost; the first-half-hour effect is gone since
about 2013; the best of K lucky rules needs a field-wide test; an arena needs years, not weeks, to confirm a
modest edge.

**Engine.** `qlab/intraday/` and `research/CONVENTIONS-INTRADAY.md` (version 1.3). One agent built it from
the page; another wrote 120 tests from the page alone; their disagreements exposed holes in the page's
look-ahead test (a single peeking decision, long-history rules, rare-day branches, a field that carried
future splits, rules that sit out a day because of later bars), each closed. The engine agrees with the
second agent's own implementation on about 2,500 random panels.

**Contest machinery.** `qlab/research/contest.py` (Reality Check, SPA, luck Sharpe, forward-test length) and
`qlab/research/league.py`. Calibration on real SPY minutes with random no-information rules (200 contests of
16, each stretch): twin test passes 5.0% (2016 to 2019) and 1.0% (2020 to 2021); field tests 0 to 1%; in
2020 to 2021 a random rule made money at double cost in 84% of contests.

**Slate.** 16 DRAFT rules in `research/drafts/league-1/` (mechanism analyst, before any intraday result
existed), coded in `qlab/intraday/rules_a.py` and `rules_b.py` with tests on synthetic prices. Signal-only
counts on 2016 to 2019 (weights alone, no returns): from 0.015 round trips a day (L15, 15 trades in four
years) to 11 (L13) and 8.4 (L03). **No draft has been run on real prices.** The contest needs the owner's
yes on four points (`docs/INTRADAY-LEAGUE.md`).

**Checks on batch 2.** An independent agent rebuilt H013, H018, H020 and H022 from the cards and raw data:
all match. A code review found twelve defects in new code (the minute check and splits, a one-sided twin,
downloader edge cases, test gaps); none changes a batch-2 result; all fixed with tests. Errata for H013 and
H022; two audit readings recorded as trials (81 before the lockbox).

**Process notes.** Mistakes of the lead's own found and fixed that night: an SPA statistic with 10% false
alarms (a noisy standard error), a waiting script that matched itself, a timestamp parse that failed on
mixed formats, and a claim that an arena would be quick. PDFs could not be read on this Mac (no `pdftoppm`),
so most papers were read from abstract pages; the notes say so item by item.

## 2026-11-29 (morning): the owner approves league 1's rule changes

Asked "Run round 1 of the contest under the three rule changes in the report?", the owner answered at about
08:30 Pacific: "yes, run the rounds." That approves, for league 1 only: 16 new ideas in one week (the field-wide
luck test replaces the six-a-week limit for this slate), a history rule for intraday ideas (at least 300 trades
over rounds 1 and 2 together, in place of G1's ten years), and the three stretches (round 1 2016 to 2019, round 2
2020 to 2021, final 2022 onward). The arena, any background job and any push are not covered.

`research/drafts/league-1/APPROVED.md` records the answer and fixes, before any run, the choices the documents
left open: finalists are judged on baselines; neighbours are counted and enter the field test; the deciding
field-wide number is Hansen's SPA test (consistent p at most 0.05); round 2 needs the look-ahead test, profit after
costs and twins at p at most 0.05; custom twins are drawn on the whole panel and cut to the scored sessions. The
noise test for these rules is the calibration of 2026-11-29 (`research/reports/calibration/`). The round runner
(`league.run_round`, `qlab league 1|2`) refuses to run unless the approval, the drafts and the research code are
committed, and records every run as a trial.

The owner also asked for more ideas, starting with "buy the rumor, sell the news" before CPI and payrolls reports,
support and resistance, and anything else, "very creative". Two literature scouts were started on scheduled-event
timing and on price levels and regimes. Anything they lead to is a separate slate with its own count.

## 2026-11-29 (late morning): league 1 ran; no champion

**Round 1** (2016-04-01 to 2019-12-31, 945 scored sessions, 47 runs, measured costs and double costs, 500 twins
a run, the look-ahead test on every run: all passed). One baseline met all four conditions: **L08**, buy SPY one
minute after a large up opening and hold to the close unless the gap is given back (164 trades, +3.27% a year
after costs, +2.78% at double cost, Sharpe 0.96, twins p 0.030). The field-wide luck test failed: best Sharpe
0.96 against about 1.16 expected from the best of 47 no-edge rules; SPA p 0.414, Reality Check p 0.648 (the 16
baselines alone: SPA p 0.197). By the rule fixed in APPROVED.md, no champion could be named from this field.

What the table says, in short: the rules that trade most lose the most. L13 (11 trades a day) paid 75% a year in
costs, L03 (8 a day) 30%. Two rules beat their twins before costs but not after: L03, QQQ above its VWAP (+10.4%
a year before costs, -19.1% after) and L10, the day's worst sector at 15:30 (+1.9% before, -4.4% after). The
owner's VWAP mean-reversion idea (L04) lost before costs as well (-1.4%), and -19.8% in 2018 alone. The gap rules
(L07, L08 and their neighbours) were the only family with profits after costs in every setting but one.

**Round 2** (2020 to 2021, 505 scored sessions, L08 only): +4.69% a year after costs, 70 trades, twins p 0.106,
so it did not hold up; with 234 trades over both rounds it also misses the history rule (300). League 1 ends with
no survivor; the 2022-onward years were not opened.

**Audit.** L08 was recomputed in plain pandas without the engine (`research/audits/league1-L08-cleanroom.md`):
round 2 matches exactly; round 1 has the same 164 trades and differs on two, both cent-exact ties with yesterday's
close that the engine resolved one minute late because it rebuilt that close from rounded adjusted prices (0.03
points a year; no verdict changes). Conventions 1.4 compute the night return from the daily file's prices
directly and ask new rules to allow for ties.

## 2026-11-29 (midday): slate 2 drafted and coded, waiting for the owner's yes to run

The owner's request ("buy the rumor, sell the news" before CPI and payrolls; support and resistance; anything
creative) went through the usual chain. Two scouts wrote six notes (`research/papers/2026-11-29-*`). The brief
(`research/drafts/slate-2/BRIEF.md`) was committed before any league-1 result was read. The mechanism analyst
wrote nine drafts and three that wait for data (d97e553). The headline evidence for the owner's idea: one
peer-reviewed study (Hu et al. 2022) finds about 10 bp in the night before payrolls, 1994 to 2018; Lucca and
Moench find no such drift; nothing in the notes documents a multi-day run-up before CPI or payrolls, so both
drafts enter one session before the release, with a five-session neighbour. The analyst's own power estimate:
expected t about 1.4 for S04 and about 0 for S08, against a hurdle of 3.0.

One agent coded the drafts (c1d571a); another wrote 125 tests from the drafts alone, compared plain
re-implementations, planted mutants (all caught), and found no fault in the code. One design issue: the twins of
the five-session neighbours can place only about half their trades; harmless under the runner, which computes no
twins for neighbours (noted in RECONCILIATION.md). Running the slate means 27 trials (21 daily, 6 intraday) and
more than six new ideas this week, so it waits for the owner's yes. Nothing has run on real prices.

## 2026-11-29 (late morning): slate 2 ran on the owner's yes; all nine rejected

The owner answered "Yes, run all nine", then "Be careful for bugs, if none of them still work, turn up the
creativity a notch" (`research/drafts/slate-2/APPROVED.md`). The seven daily drafts were registered as H021 and
H023 to H028 (only id and status changed) and run in one batch; S07 and S09 ran as league 2. A signal-only count
before the run (no returns) matched every draft's expected trade count.

| Card | Rule | A year after costs | t | Twins p | Failed |
|---|---|---|---|---|---|
| H021 | SPY from the close before monthly expiration to that open | +0.72% | 1.59 | 0.006 | G2, G5, G7, G8, G9 |
| H023 | SPY in the even weeks of the FOMC cycle | +8.96% | 3.88 | 0.002 | G9 only (DSR 0.945 against 0.95; 18 family trials) |
| H024 | TLT for 15 sessions after an FOMC day on which TLT rose | -1.26% | -0.89 | 0.994 | seven gates |
| H025 | The owner's "day of": SPY into the number, out at the open | +1.27% | 1.02 | 0.190 | G2, G3, G5, G8, G9, G10 |
| H026 | The three sector funds nearest their 52-week highs | +7.77% | 2.56 | 0.932 | G2, G3, G8, G9, G10 |
| H027 | TLT in the session before an FOMC announcement | +1.01% | 1.97 | 0.034 | G2, G5, G8, G9 |
| H028 | The owner's "day before": SPY in the session before, out at its close | -0.15% | -0.14 | 0.525 | eight gates |

H023 is the near miss: it beat 99.8% of its twins, earned 3.65% a year more than its share of SPY (alpha t 2.12),
and fell short only on the correction for the number of ideas tried in its family. It stays rejected; the
lab's rules do not allow bringing it back with a filter or in another fund. League 2: S07 (a $5 round-number
break) and S09 (a bounce at yesterday's low) both lost before costs and did worse than their twins (SPA p 1.0);
all 53 intraday round-1 runs together give SPA p 0.421. A clean-room recomputation of H023, H025 and H028 without
the engine matches to four decimals (`research/audits/batch3_cleanroom.py`). Every run is in the ledger.

Since none of the nine passed, the owner's instruction applies: a third slate, more creative, from a new brief
committed before any of its research.

## 2026-11-29 (afternoon): slate 3, "more creative", all eight rejected

Two scouts (eight notes: payment and tax calendars, settlement and roll calendars, predictable rebalancing,
behavioural calendars, lead-lag among the funds, combination forecasts, small frozen models, the bond close and
gold fix) found that most creative ground is untested or dead: daylight saving, Jewish holidays and the gold autumn
effect are DEAD; lunar phases WEAKENED; Social Security, VIX settlement and tax dates untested for prices. The
analyst wrote eight daily drafts (no intraday idea reached the 300-trade rule), coded by one agent and tested by
another (122 tests, 21 of 21 mutants caught). T05's settlement calendar and T06's moon formula were checked
against published dates before registration. Registered as H029 to H036 and run in one batch:

| Card | Rule | A year after costs | t | Twins p | Failed |
|---|---|---|---|---|---|
| H029 | SPY on days a model risk-control fund must buy back exposure | +0.04% | 0.10 | 0.098 | seven gates |
| H030 | EFA the night after a large SPY fall | +2.87% | 1.87 | 0.018 | G2, G8, G9 |
| H031 | SPY the session after the mid-month payday | +1.46% | 1.80 | 0.008 | G2, G6, G8, G9 |
| H032 | SPY in the settlement window before tax dates | -0.23% | -0.33 | 0.499 | eight gates |
| H033 | SPY on VIX settlement Wednesdays | -0.16% | -0.36 | 0.719 | seven gates |
| H034 | SPY in the half of the lunar month around new moons | +6.09% | 2.90 | 0.190 | G3, G8, G9 |
| H035 | Monthly SPY/IEF split by a vote of LQD's month and the T-bill rate | +8.58% | 3.31 | 0.094 | G3, G8 |
| H036 | The three sectors with the best walk-forward combination forecast | +7.98% | 2.24 | 0.629 | G2, G3, G8, G9 |

The rules that made money (H034, H035, H036) did so by being in stocks much of the time; none beat its twins
convincingly or earned alpha over the funds it held. A clean-room recomputation of H030 and H035 without the
engine matches to four decimals (the first H035 check differed by 0.006 points a year; the fault was in the check's
handling of the panel's last month, fixed). In all, 33 daily ideas and 18 intraday rules have now been tested;
two (H004, H007) remain in shadow.

The owner's next instruction applies: "At the end if NOTHING still works then maybe we come up with certain rules
that if any stocks go out of, we do certain stuff like buy or sell ... we monitor ALL of the stocks".
`docs/STOCK-SCANNER-PLAN.md` sets out what that needs: a dated S&P 500 member list and minute bars for about 700
stocks (two downloads, his yes), a day-at-a-time engine, measured stock spreads, and his decision on short selling.

## 2026-11-29 (evening): league 4, the stock scanner, starts on the owner's "top 200 only"

- **The owner's words** are quoted in `research/drafts/league-4/APPROVED.md`: "Let's do the top 200 only", then a
  bot that trades more often than the month-end bots, "something that has a very high chance of working, changing
  it, and not changing it slightly (because that would be overfitting)", "significantly better than a coin flip",
  from "lots of research into what these stock experts are saying and these research papers", ending in "a unique
  idea". Short selling was not answered, so league 4 is long-only.
- **His method in the lab's terms:** families with the best evidence first; each draft's neighbours differ in kind;
  one "second try" per family after round 1, written down before it runs and judged on round 2 and the final, never
  on the round it was designed from.
- **Data:** the member list is 5.5 MB, not the "about 1 MB" I had told him (the 28 KB start-and-end file in the same
  repository loses stocks that left the index and returned). Alpaca's `asof` mapping handles renames and failures
  (FB to META, TWTR, SIVB checked); a spell named by its later ticker is tried on its end date (AABA for Yahoo).
  Seven spells have no early bars under the list's ticker (Baker Hughes, Wyndham, FMC Technologies, Alcoa/Arconic,
  Delphi/Aptiv, Ingersoll-Rand, Paramount Skydance's last weeks); none was ranked in those months. Alpaca's history
  starts 2016-01-04, so rankings start in April 2016. The one-minute history is about 3,000 stock-years (about
  6.8 GB, five hours), so the 15-minute bars (identical to the minutes added up, checked on AAPL) come first.
- **Bugs found in my own downloader:** `asof=nan` was sent for current members (all their minute requests were
  refused; fixed and restarted); a spell's coverage was first measured from 2015, before Alpaca's history begins.
- **Conventions:** `research/CONVENTIONS-STOCKS.md` 1.0, committed before any rule exists: 30-minute bars, official
  open and close, nights held, corporate actions from adjusted closes (Alpaca's dividend adjustment checked to be
  multiplicative), entries only inside the month's top 200, closing-auction decisions at 15:45, a stock that stops
  trading after halving ends at zero, costs from sampled quotes, and the stock-swap twin (same moments, random
  stocks from the same day's top 200).

## 2026-11-29 (evening): league 4 round 1, five stock rules on 2016-2019: no finalist; one real overnight edge

- **Research and slate.** Five scouts (notes `2026-11-29-what-lasts-in-single-stocks.md`, `night-and-day`,
  `dated-demand`, `practitioner-rules`, `stocks-against-their-peers`); the mechanism analyst wrote D01 to D05
  (19 runs); checks: earnings are released outside trading hours (D05's premise), Connors' rules (D02). Coded by one
  agent, tested by another from the drafts alone (42 of 43 planted bugs caught). Signal-only counts matched except
  D01/D05's residual versions, which renew most picks (run as written).
- **Data fixes before the run:** Alpaca's adjusted closes missed corporate actions that would have shown as false
  nights: UTX 2020-04-03 -70%, DowDuPont 2019-06-03 +115%, CSX 2021-06-29 -66%, and the spin-offs of Yum China,
  Adient, Bioverativ, Equitrans, Viatris, Organon and Kyndryl (`data/reference/sp500/action_corrections.csv`).
- **Round 1 (2016-04 to 2019-12, 945 sessions):** no finalist. Baselines after costs: D01 +18.0% (twin p 0.130),
  D05 +16.8% (0.172), D03 +6.0% (0.192), D02 +2.7% (0.226), D04 -19.3% (0.421). SPA p 0.047 against cash. The
  volatility-matched twin decided: D01 would have passed against unmatched twins (p 0.024).
- **One real edge:** D04.n1, overnight winners over 252 nights held overnight, beat its twins with p 0.002, the same
  before costs (+17.2% against +11.8% a year); but it lost 8.2% a year after costs, because the conventions charge
  opening-auction orders the 09:31 quoted half-spread (median 7.4 bp). Notes: `research/reports/league-4/round1-notes.md`.
- **Next, waiting for the owner:** second tries (at most one per draft, judged on 2020-21 and the final only); the
  most promising depends on measuring what an opening-auction order really costs, a change of conventions.

## 2026-11-29 (night): league 4 rounds 1 and 2 corrected, audited; the held-back final: no rule passed

- **Bugs and data defects found and fixed before the final, each with a re-run:** the panel's fund bars were on a
  different price scale from the funds' split-adjusted daily prices (P15; round 1 re-run, 12 unaffected runs identical);
  Alpaca data outages and placeholder bars (conventions 1.5 and 1.6; round 2 re-run twice). Three independent
  clean-room audits matched D06, D08 and D09 on round 2 exactly under each version.
- **The owner's choices before the final:** "Same as the close" (the open charged like the close, conventions 1.4);
  "Require it in the final" (each draft's own t-hurdle); and, if none passed, run the closest rule labelled UNPROVEN,
  with "closest" defined before the final.
- **Round 2 (2020-21, conventions 1.6):** D06 +21.6% (twins p 0.002), D08 +25.7% (0.024), D09 +33.9% (0.034) held up;
  D07 failed (0.126); SPA p 0.072, so no champion.
- **The final (2022-01-03 to 2026-11-27), opened once per rule:** none passed. D06 -0.4% a year after costs (gross
  +18.5%, costs 18.9%; twins p 0.002, the third period in a row); D08 +4.0% (twins p 0.391, t 0.78); D09 +16.0% (twins
  p 0.078, t 1.44 against its hurdle of 3.0, beta 1.32); SPA p 0.147. By the fallback, D09 (four of six conditions, as
  D08, and the lower twin p) runs as the daily shadow bot, labelled UNPROVEN.
- **What it means:** choosing stocks for the night by their year of overnight gains (D06) is the most consistent
  edge found (beat its twins in 2016-19, 2020-21 and 2022-26), but two auction trades a night cost more than it earns.
  D09's picks beat 92 to 98% of random same-volatility stocks in all three periods, not enough to pass, and much of
  its return is a 1.3 beta.

## 2026-11-30 (morning): the stock bot's review fixes, and the improvement bank

**What the owner asked.**
- "Yes, fix them" (the bot's remaining review fixes).
- His idea of a bank of improvements, "change just one thing" each time, with a second bank so "we don't overfit the
  past data".
- To use incoming live data to make D09 "more proven".
- "A solid bot that can survive everything and improve over time if needed".

**What was done.** The bot's first live day ran on the old code while the fixes were built and tested in a separate
worktree (`bot-fixes-1130`). They were merged after that day's REFRESH. The fixes:
- the bot's own process, lock and time budget;
- catch-up in full;
- today's decision before older bookkeeping, and quiet windows;
- `run-phase` windows and real dry runs;
- the nightly self-check;
- stop rules C, D and F, and `resume`;
- the cash rate;
- REFRESH without 15-minute bars outside the universe;
- the twins' volatility measured with history (conventions 1.7).

There is one regression test per fix. An independent reviewer read the diff before the merge.

**The bank** (`research/bank/README.md`). Four lanes:
- **Fix:** never the rule's picks; a regression test each.
- **Rule:** one change, its reason first, only on data the rule was never judged on, every trial raising the bar.
- **Watch:** nothing changes until 60 live sessions or a published study.
- **Evidence:** the frozen rule on fresh data, once.

`spent-data.yaml` records that all of 2016-2026 in the top 200 is spent for D09. `qlab bank check` is in the test
suite.

**Live data and "more proven", in numbers** (red-team step 3). At the final's edge (about 4.8 points a year over the
twins' average), live data need about 9.5 years for t = 2 against 500 twins. So live data serve to catch breakage
(nightly), to check costs (100 trades), to stop a failing rule (thresholds set beforehand), and to keep a weekly score.

The forward test is pre-registered (`research/bank/D09-forward-test.md`): yearly checkpoints at p <= 0.005 each. The
quickest new evidence is E001, D09 unchanged on ranks 201-400. It waits for the owner's yes to a download.

**A second independent review, before the merge**, found 12 defects in the fixes. The worst: the nightly CHECK would
have crashed on every session from 12-01, because the kept bars were read through the one-row-a-day reader. Also:
- almost any difference counted as "explained";
- a catch-up summary could be dropped;
- a sleeping run would have been killed as stuck;
- waiting and stopped phases restarted every tick;
- the cost check's fallback was biased;
- C and D went silent after a restart;
- the bank's guard counted trials backwards and never spent looked-at data;
- an older defect: a booked decision could be undone.

All 12 are fixed, each with a test: bank entries B021 to B031, B031 being a check added along the way for a run that
dies silently. The self-check now replays twice: with the decision's own data (it must match), then with the stored
data (a difference is a data revision only if the bars changed).

**Not done.** The member-list refresh and E001's download both need the owner's yes. Nothing about D09's rule changed.

## 2026-11-30 (midday): the research loop from the owner's guide; regimes

The owner sent Ray Fu's guide on a self-improving AI trading research loop and asked to build on the research done.
Mapped step by step (`research/memory/README.md`), the lab already had every testing rule the guide asks for, most of
them stricter. Built the missing parts on branch `research-loop`: the daily report and Discord now show each fund
bot's would-be result since promotion (a shadow bot showed $0.00); the memory (`qlab memory`) with lessons and
results by market regime; the weekly critic (`qlab critic`); a cap of five tested changes per rule in the bank; and
the research agents told to check the memory first.

The regime definitions were fixed before any result was split (`qlab/research/regime.py`). A first draft measured
volatility against its own last year; its test showed that labels a fifth of any calm stretch "volatile" by
construction, so a fixed 25% a year replaced it before anything was split. Results (descriptive, no trial):
- D09 (2020 to 2026): by regime, +51% a year in rising markets (t 5.2), -44% in choppy ones, -94% in falling ones.
  That is the market's move times beta 1.30. After the market: +3.7% (t 0.5), +3.5% (t 0.3), +1.3% (t 0.0) in
  rising, choppy and volatile markets, and +67% (t 3.3) over only 53 falling-market sessions. No regime filter is
  proposed; the falling-market pattern is at most a watch item.
- H004 (2002 to its lockbox look): after the market, +23% a year in volatile markets (t 2.5), +1.7% to +5.0%
  elsewhere. H007: +3% to +8% outside volatile markets, +1.9% (t 0.4) in them.
Lessons are in `research/memory/lessons.yaml`.

## 2026-11-30 (afternoon and evening): the switch-over, B032, the monitor's label, E001 held for SEC filings

- The bot's first decision (12:47 Pacific): SNDK bought, MCHP for its control. A second pick renewed a position the
  rule's history held; the flat live book never buys those, as the backtests' start-flat rule says.
- The self-check's dry run on a copy of the live ledger failed for want of XEL's 2024 and 2025 bars: XEL returned to
  the top 200 in December 2026 after 2023, and the panel needs every year between a stock's first and last ranked
  month. B032: the month-end REFRESH downloads such years into the research cache. With XEL's 2024 to 2026 fetched,
  the dry run matched; the live folder moved to the tested branch at 13:54, and the first live self-check matched.
- The evening check-in noticed the monitor calling H004's +5.93% (five sessions) "inside" a range topping at +1.56%.
  The monitor now flags a result above its range as well as below. The figure is SPY's rally while H004 held SPY.
- E001: held to test a news filter in the same batch. Alpaca's news history starts on 2026-04-29 (probed: Apple and
  Alaska Air, every March from 2017 to 2026, nothing), so the filter will use SEC 8-K filings (earnings, restatements,
  departures), which the SEC served to a generic program name. The owner's ideas: R001 (news), R004 (up over the
  month, down over the week; D02 and seven dip-buying rules failed before).
- On the owner's question "how do we keep improving all of them without overfitting, and make sure we do it":
  `docs/IMPROVEMENT-LOOP.md`. The three running edges' daily results correlate at 0.02 to 0.23 (2020 to 2026). The
  Saturday sprint now runs the critic and the bank review, and the monthly portfolio review on first Saturdays.


## 2026-11-30 (late evening): E001's data checked before its look

- The download ended at 17:37 Pacific: 3,537 key-years of 15-minute bars, none refused; spreads measured for 492 of
  553 stocks (the rest take the cost model's written fallback, 0.8% of stock-months). No result was computed.
- The conventions' corporate-action checks (section 1b) on the band, over its months and the 60 sessions before each
  (the twins' volatility window): nights beyond 20% (125: deals, earnings and crashes, told apart from data errors by date, volume and whether
  Alpaca booked an event; seven 2026 ones were matched to news reports),
  open-to-close moves beyond 20% (51), booked events still beyond 5% (8), and known spin-offs one by one.
- Fixed before the look: one security listed twice by the member list (KORS and CPRI, CCE and CCEP; counted once,
  so 24 months take the next stock at rank 400 and the band is 552 stocks); ARNC_20200405's file, which becomes the
  spun-off Arconic Corp. on 2020-04-01 (it now ends on 2020-03-31); 13 corrections in the table (a merger's cash,
  Under Armour's share-class swap, and nine spin-offs Alpaca misses or misvalues). Left as in the top 200: bad
  opening prints with normal closes, spin-off nights within 5%, and errors outside every window that can touch E001.
- The one missing year the fix added (COO 2016) and four spread windows were fetched from the live folder, where the
  keys are read: the second checkout has none, and its first try wrote twelve empty quote rows that were removed
  before they could pass for samples.

## 2026-11-30 (night) to 2026-12-01: R001, the SEC 8-K news filter, built; E001 and R001 looked at once each

- **The owner's word.** At about 22:50 Pacific, going to sleep, the owner wrote to the session building R001: "keep
  running and take your time, accept everything automatically using your best judgement". Two steps were waiting on
  his yes: the SEC download and the batch look. The session took his word as that yes for both, wrote each call down
  (here, in `data/reference/sec/README.md` and in `research/bank/E001-plan.md`), and kept the other limits: nothing
  pushed, nothing merged into the live folder, no heavy run between 12:20 and 14:00.
- **The SEC data, 22:51 to 23:14** (`data/reference/sec/README.md`). data.sec.gov's company files and EDGAR's entity
  search answer a generic program name with no email; www.sec.gov refused it (HTTP 403), so nothing uses it. 2,081
  requests, 287 MB as served, 43 MB gzipped in the cache, at most five a second.
  - Every key of the top 200 and of ranks 201 to 400 was matched to its SEC company and checked against that
    company's own filings over its ranked months: 695 of 697. First Republic Bank and Signature Bank reported to the
    FDIC, so they have nothing to read (65 band stock-months of 25,600).
  - The checks caught tickers now used by other companies (SE, BBT, PARA, SATS, LB, STI, APC, ADT, SNDK, and the
    pre-2017 DD and DOW), companies that changed their SEC registrant inside the tested months (Disney, Cigna,
    Broadcom, Fox, Apache, Bunge, BlackRock, Exxon Mobil, Xerox, WestRock, Baker Hughes, and Johnson Controls, whose
    number was Tyco's until 2016), and one wrong number of the session's own (Praxair).
  - 89,608 8-K filings with their acceptance times, which are UTC: item 2.02 results cluster at 06:00 to 09:30 (51.7%)
    and 16:00 to 17:30 (40.8%) New York time.
- **The literature scout first** (`research/papers/2026-11-30-reversal-after-news-and-sec-filings.md`). Reversal is
  weaker after news (ALIVE as a direction, to about 2020, mostly in small stocks); post-earnings drift in large US
  stocks is DEAD since about 2006-10; most news lands overnight, outside D09's trading-hours signal; drift after 4.02
  and 5.02 filings is CONTESTED. A weak prior.
- **R001's card** (commit 2e714ef, `research/drafts/bank/R001-news-filter.md`), before any result: D09 with one change,
  eligibility. A stock with an 8-K of item 2.02, 4.02 or 5.02 counted for one of the five formation sessions is
  neither bought nor renewed. A filing counts from the first 15:30 cut after its acceptance (12:30 on an early close).
  Neighbours: results only, any 8-K, three sessions, ten sessions. Judged only by the bank's bar: twin p at most 0.05
  (R001 is D09's first rule-lane trial), t at least 3, the neighbours agreeing.
- **The code** (commit c795b67): `qlab/data/sec.py` (the fetcher and the map), `qlab/stocks/news.py` (the session rule
  and the flags, read-ahead 0 in the look-ahead test), the class `trading_hours_residual_reversal_news` (kept out of
  league 4's registry), `qlab/research/r001.py` (`qlab r001 check|run`). The tests check every committed filing against
  its session's cut, that moving, removing or adding filings after a moment never changes a decision before it, that a
  planted rule reading the next session's filings fails the look-ahead test, and that the runner records its look
  before computing and never computes it twice.
- **A clean-room check before the look** (commit da2391c, `research/audits/R001-filter-cleanroom.md`): an independent
  auditor rebuilt the filter's inputs from the card and the SEC files alone for 120 edge-case stock-days, the baseline
  and the four neighbours. All 600 answers agreed with the lab's code. The card now writes down the two readings it
  asked for, both what the code already did.
- **The full suite** on da2391c: 1,903 passed, 1 skipped.
- **The batch look, 00:00 to 00:29 Pacific on 2026-12-01**, from the second checkout with its code at da2391c, each
  look recorded in the lab's ledger (`lockbox_access`) before it was computed. The checkout has no ledger of its own,
  so the run pointed the ledger path at `~/coinflip-lab/var/lab.db`; nothing else was read from or written to the
  live folder. S&P 500 ranks 201 to 400, scored 2016-04-01 to 2026-11-27 (2,681 sessions), after costs, over cash, 500
  volatility-matched stock-swap twins, the look-ahead test on every run (all passed).
  - **E001, D09 unchanged: did not pass.** +10.15% a year (before costs +12.20%, at double cost +8.10%); its twins
    +9.48%; **twin p 0.339** (needs at most 0.05); t 1.27; 5,078 trades; beta to SPY 1.17, alpha -4.67% a year
    (t -0.98); worst fall 55.9%. By year: 2016 +7.7%, 2017 +19.5%, 2018 -2.3%, 2019 +27.9%, 2020 +29.6%, 2021 +28.4%,
    2022 -24.7%, 2023 -4.7%, 2024 -2.5%, 2025 +3.9%, 2026 +6.0%. As planned (`research/bank/D09-forward-test.md`):
    D09 stays UNPROVEN and the live forward test continues; p is under 0.5, so it is not a retire condition.
  - **R001, D09 with the 8-K filter: rejected.** Baseline +12.23% a year (at double cost +10.18%); its twins +9.79%;
    **twin p 0.092** (needs at most 0.05); **t 1.55** (needs 3); 5,081 trades; beta 1.15, alpha -2.38% (t -0.50).
    Neighbours: results only +11.02% (p 0.24), any 8-K +11.08% (p 0.19), three sessions +10.30% (p 0.27), ten
    sessions +9.94% (p 0.53); all made money after costs, median +10.66%, so they agreed. The filter saw a company for
    99.7% of the band's stock-sessions and held back 12.5% of them.
  - **Beside it, not deciding**: R001 minus D09 on the same stocks and sessions, +2.08% a year, t 1.45.
- **What it means, in plain words.**
  - On 552 stocks it never traded, D09 did about as well as random stocks of the same jumpiness bought and sold at the
    same moments (+10.2% against +9.5%). Most of its return is being in the market (beta 1.17). That is the second
    independent test without evidence that its picks are better than chance (the top 200's final: p 0.078).
  - The news filter pointed the right way here (+2.1 points a year over D09; four of its five versions made more than
    D09, the ten-session one slightly less), but by an amount luck often produces, and the filtered rule still did not
    beat its own twins clearly (p 0.092, against a bar of 0.05). By the card it is rejected. It may not
    come back as a rescue on these stocks: they are now spent for D09 and every change of it.
- **The register** (`research/bank/bank.yaml`): E001 done (looks 1); R001 rejected (one trial; the next change of D09
  needs p at most 0.025, four changes left); R002 to R004 can now be tested only on live data; R001's test data was
  narrowed to the band it was looked at on, so the guard does not count D09's live record as spent.
  `STRATEGY_REGISTRY.md` was regenerated from the ledger (read only): 209 trials, 8 lockbox looks.
- Nothing was pushed, and nothing was merged into the live folder: the stock bot runs D09 unchanged (its behaviour
  fingerprint test passes on this branch).

## 2026-12-04 (after the close): weekly sprint, run early; H037 registered, not run; first monthly review

- **The owner's request** (2026-12-04): run this week's sprint early, as the sprint of Saturday 12-05 with the monthly
  review; no 150-minute limit (usage checked before each step; stop at half the weekly allowance); favour ideas with
  out-of-sample support, many independent bets on data the lab holds, low costs, and a different kind from the
  rejected ones. Started 13:56 Pacific after the stock bot's CHECK and the fund tick's POST_CLOSE were both DONE.
- **Checks.** Data refresh: all series usable. Full suite passed before any change. `qlab bank check` passes; no
  incident waits.
- **Live week** (critic `research/reviews/review-2026-12-04.md`): H004 +6.10% over 9 sessions, above its range; the
  rule held SPY from the 11-20 close to 11-30 and SPY rose 6.25% (one night +5.0%), so luck in the market, not a bug.
  H007 -0.07% (watch stays). D09 -1.03% over 5 sessions, control -0.26%, live p 0.88; five of five self-checks
  matched; measured half-spread 0.63 times the model over 9 buys.
- **Reading** (four notes, 2026-12-04-*): earnings-announcement premium CONTESTED (about 0 to 30 bp per report in
  large US stocks since 2010); Treasury auction cycle WEAKENED (since 2010 mostly inside month-end, overlapping H007);
  insider purchases WEAKENED for large caps after the filing; short-term momentum CONTESTED after its sample.
- **Chosen:** one card. H037, the earnings-announcement premium (family event_risk_premium, novelty transplant, t
  hurdle 2.0, four neighbours, stock-swap twin), memory checked: D03, D08, R001, H005, H006, H013, H023, H025, H027,
  H028, D04, D06. Dropped before a card, for power: auctions (overlap and decay), insider buys (50 to 90 events a
  year), short-term momentum (12 bets a year). The week's card count: R001 (12-01) and H037, two of six.
- **Not run, on purpose.** G1 (10 years before 2022) and G5 (a profit before 2016) cannot be met by stock data, which
  starts 2016-01-04; G5 would reject H037 by the calendar. H037 is AWAITING_DATA until the owner rules
  (`research/drafts/stock-gates/PROPOSAL.md`: A, a stock G1/G5 with a ranks 201-400 replication look and a stock noise
  test; B, league-style conditions; C, wait). No gate was changed.
- **Built:** `qlab/stocks/earnings_rules.py` (class `predicted_earnings_window`, not imported by the live side) and
  `tests/test_h037_earnings.py` (12 tests: by-hand entries and exits, quiet and cycle checks, places, the look-ahead
  test with a planted leak caught, filings after a moment never change earlier decisions). Signal count on positions
  only (no returns): 2,833 trades 2017-2021, 6.1 nights each, 94.3% of exits on a real report session. The class's
  default late cap (2) disagreed with the card (5) and was set to 5 before the commit.
- **Monthly review** (`reports/monthly/2026-12.md`): no kill rule near; H004 and H007 partly one bet; D09 mostly the
  market; no ledger backups exist; free disk 17 GB (42 GB on 11-27). Noise test not due (last 2026-11-21).
- **Bank:** W001 to W004 at 5 sessions, each with what was seen.

## 2026-12-04 (evening): the stock gates (option A), built and checked before any run

- **The owner's decision.** "Yes, option A" (about 15:20 Pacific), quoted with the proposal text and the lab's readings in
  `research/drafts/stock-gates/APPROVED.md` (26c8ea3). It covers the stock G1 and G5, the stock noise test and H037's
  pre-lockbox run. It does not cover the lockbox look, the ranks 201-400 replication look, any promotion, push,
  download or scheduled job. The interface was written before any code (`SPEC.md`, 212f73b).
- **What changed in the gates** (`qlab/research/gates.py` only gained lines; a test pins the fund gates' text to 212f73b):
  - **G1 for stock cards:** at least 60 trades over the whole stretch from the rule's first scoreable session to
    2021-12-31. No 10-year condition.
  - **G5 for stock cards:** two halves fixed by date. A rule that starts in 2016 is split at the end of 2018; one that
    needs a year of history first (H037) starts in 2017 and is split at the end of 2019. Both halves above zero after
    costs over cash, at least 55% of years up, no year above 40% of the profit.
  - **Everything else as written:** G0, G2 to G4, G6 to G10 and the verdict rule are the fund ones, computed by the
    same code. For stocks, G3 uses the stock-swap twins matched on volatility (conventions 1.7), 500 for a card.
  - **Replication:** `qlab promote` refuses a stock card unless its one look on ranks 201-400 passed (after costs above
    zero, twins p at most 0.05, card unchanged since its lockbox look). The look's code waits for the owner's yes to a
    lockbox look. For now no stock card can be promoted by `qlab promote` at all.
- **New commands.** `qlab research run H0xx` hands a stock card to `qlab/research/stock_runner.py`, which refuses unless
  the card, the code, every tracked file and the data files are committed, and the ledger is the lab's own (not new,
  not empty). It records each run as a trial as soon as its numbers exist, before any gate. `qlab noise-test --stocks`
  is the stock calibration (200 no-edge rules, 100 twins each, one verdict row in the ledger, never trials).
- **How it was checked.**
  - One agent built it (4ee748b, 3283f5a, 41fbea3, a4fdbe9; fixes 91e6147, 202aa0b).
  - Another wrote 254 tests from the spec alone, without seeing the code, with a reference version and 55 planted
    wrong versions, every one caught (a691349). All 254 passed on the code the first time they met it.
  - A mutation pass on the real code: 72 single-edit faults, 69 caught. Two tests added catch the other three (7767beb).
  - An independent review (`research/audits/stock-gates-review.md`, its experiments in `stock-gates-review/`): no
    blockers. Four should-fix items:
    - **S1, fixed (91e6147):** pre-lockbox costs had mixed in spreads measured on 2022-2026 quotes for 20 stock-years
      of 2017-2021 (13 stocks). Pre-lockbox runs now use the spread table up to 2021 only, as league 4's round 2 did.
    - **S2, recorded, not changed:** G3 is lenient for a rule that holds stocks over their own reports. On 200 made-up
      markets with report-night jumps but no premium, H037's rule beat its twins at p 0.05 or less in 9.0% of markets
      (5% jumps) and 11.0% (8% jumps) instead of 5%; with no jumps, 4.5%. G2 and G8, which use the rule's own spread
      of returns, kept their size (G8 0.5% to 1%). The calibration cannot show this, because its random rule carries
      the same risk as its twins. **How H037's G3 is read, fixed before its run:** as approved, p at most 0.05 decides,
      and this measured size is reported beside it. A twin test that uses the rule's own spread for event-timed stock
      cards would be a gate change, for the owner to decide.
    - **S3, fixed (202aa0b):** a run from a worktree would have used a new, empty ledger (and an easy G9). Both
      commands now refuse a ledger that is new or holds no earlier trial.
    - **S4, fixed (01bcc0c):** H037's card text.
  - H037's card was unblocked before any run (01e96c7): status CARD, the twin field `stock_swap`. Its rules,
    parameters, neighbours, hurdle and stretches are unchanged.
- **Next:** the stock noise test on real data, then H037 and its four neighbours if it passes.

## 2026-12-04 (evening): the stock noise test passed; H037 rejected before its lockbox

- **The merge.** The branch `stock-gates` (feba986; full suite 2,321 passed, 1 skipped) was fast-forwarded into this
  folder at 17:43:54 Pacific with the tick's and the stock bot's locks held (0.04 s). The next tick exited 0 with an
  empty error log; `qlab status` and `qlab stockbot status` still say every bot's rules are unchanged.
- **The stock noise test passed** (`qlab noise-test --stocks`, 17:46 to 17:54 Pacific, code feba986, data
  701573fad735; `research/reports/noise_test_stocks.md`, committed 12e9f59). 200 no-edge rules hold random top-200
  stocks over random windows (half scored from 2016-04-01, half from 2017-01-03), each beside 100 stock-swap twins,
  costs from the spreads measured up to 2021. **1 of 200 passed all six gates read: 0.5%, against the limit of 5%.**
  By gate: G1 100%, G2 19.5%, G3 4.0%, G4 91%, G5 32%, G8 0.5%. G2 passes often because random stocks rose in 2016 to
  2021; G3 and G8 are what stop luck. The one rule that got through (rule 126: +11.41% a year, t 3.32, twin p 0.010,
  alpha t above 2) is the kind of false pass the 5% allows. In the ledger as one verdict row (NOISE-STOCKS, PASS), not
  as trials. It took 8.4 minutes, not the 4 hours estimated: the twins are scored from the trades directly.
- **H037, the earnings-announcement premium: REJECTED before its lockbox** (`qlab research run H037`, 17:54 to 17:56
  Pacific, code 12e9f59, card 7a0eb282b435; ledger trials 213 to 217, each recorded before any gate;
  `research/reports/H037/prelock.md`, committed 50d2a75). Each month's top 200, scored 2017-01-03 to 2021-12-31, after
  costs (2.2 bp a side on average), in excess of cash:
  - +6.28% a year (before costs +6.91%), Sharpe 0.76, **t 1.79** (needs 2.0). 2,829 trades in 302 stocks, 6.1 nights
    each, 34% of capital invested on average. Beta to SPY 0.26, **alpha +1.79% a year, t 0.59** (needs 2).
  - **Its 500 twins** (the same trades moved to random top-200 stocks of the same volatility) made +5.98% a year on
    average. The rule beat 63% of them: **p 0.367** (needs 0.05; unmatched twins p 0.473). The gap, about 0.3% a year,
    is about 2 bp per report. In these stocks and years the premium was about zero: the bottom of the published range
    (0 to 30 bp).
  - **G5:** first half (2017 to 2019) +2.30% a year, second half (2020 to 2021) +12.24%; 4 of 5 years up, but 2020
    alone was 52% of the profit (limit 40%). By year: 2017 +3.2%, 2018 -11.4%, 2019 +16.4%, 2020 +17.2%, 2021 +8.0%.
  - G9: deflated Sharpe 0.348 with 32 trials in the family (needs 0.95). G10: q 0.367 in a batch of one.
  - Passed: G0 (the look-ahead test at 1,095 decision points, every one of the rule's 1,015 changes of holding
    included), G1 (2,829 trades over the whole stretch), G4 (+5.66% at double costs), G6, and G7 (every neighbour made
    money: entering two sessions ahead +2.17%, ten sessions ahead +9.85% with t 2.30, giving up two sessions after the
    predicted date +6.57%, ten sessions after +6.51%).
  - The review's caveat about G3 for event-timed rules (S2) did not come into play: G3 failed by a wide margin.
- **What it means, in plain words.** Owning a top-200 stock over its earnings report made money in 2017 to 2021, but
  no more than owning a random stock of the same jumpiness over the same days. The money came from being partly in a
  rising market, not from the reports.
- **What may not happen next.** The ten-session neighbour did best (+9.85%, t 2.30), but it was never compared with
  twins, and picking the best of five settings after seeing them is the forking-paths error the lab exists to avoid.
  It is not a rescue of H037. A card for it would be a new hypothesis noticed in data (t hurdle 3). H037's lockbox
  (2022 on) and its ranks 201 to 400 look stay closed: a rejected idea is not looked at again.
- **Ledger:** 214 trials, 8 lockbox looks; `STRATEGY_REGISTRY.md` regenerated from it. The week's new cards are still
  R001 and H037 (two of six).

## 2026-12-04 (night): the weekend's second stock batch: three notes, no card

- **The owner's word.** "Yes, this weekend" (Friday about 18:15 Pacific) to a second batch of up to four new stock
  ideas through the stock gates, after his ask for progress "to eventually have a proven trading strategy". Run by a
  side session from 18:22 (`var/SPRINT_RUNNING` written then, removed at the end). The week's count before it: R001
  and H037, two of six.
- **Read first:** the status file, the last two weeks of this log, the registry, `reports/weekly/2026-12-04.md`,
  the stock-gate spec and approval, H037's card and result, the single-stock notes of 11-29 and 12-04, the sprint
  checklist. Memory searched (buyback, blackout, month-end, momentum, losers, earnings, dividend, turn of the month):
  nothing on buybacks or blackout windows; ids checked H003, H004, H007, H009, H014, H031, H037, R001, D01 to D09.
- **The SEC cache's coverage, checked before choosing:** every form type since 2015-10 for the 667 mapped companies,
  steady by year: about 8,500 8-Ks, 1,780 10-Qs, 590 10-Ks, 585 proxy statements and 42,000 Form 4s a year in
  2016-2021 (the index gives no buy or sell direction for Form 4s).
- **Three literature notes** (`research/papers/2026-12-05-*`, commit 5c93763), each scout reading the registry and the
  memory's rules first and no results:
  - `buyback-and-insider-windows-after-earnings.md`: **CONTESTED.** Buybacks more than double in open-window months
    (Dittmann et al., JAE 2025), but the two return tests found no difference between open window and blackout (State
    Street, S&P 500 heavy repurchasers, 1994-2018, about 0.18% a month each side; O'Shaughnessy, large stocks,
    1983-2016, 3.3% against 3.2% a year). Employee selling after the window opens: one 2022 NBER draft (Hartzmark and
    Solomon, all US stocks, equal-weighted), top 5% by stock pay -1.17% over days 0 to +3 (t -5.5), about 0.92% back
    over days +4 to +20, nothing below the 80th percentile; left out of the published AER 2025 version; probably
    smaller in large firms. Needs stock-pay data the lab lacks.
  - `month-end-cash-selling-in-the-cross-section.md` (the paper read in full this time): losers of months -12 to -2
    fall about 8 bp a day in [tau-9, tau-4] (S&P 500 members -8.77 bp, t -2.71); T+1 moved it a day later from
    2024-05-28. Winners inside the window: **DEAD** (+0.65 bp a day over outside it, t 0.39). Buying the losers when
    the window ends: **CONTESTED** (about +14 bp to tau+4, given back by tau+9; the scout's power estimate t about
    0.5 over about 118 windows, about 0.35 on the 60 before 2022). The window-return sort (losers beat winners by
    0.72% over T-3 to T-1, t 4.19, 1995-2013) is short-term reversal timed to month-end: a form of D01 to D09 on
    spent data.
  - `dated-sec-filing-events-in-large-stocks.md`: no filing type other than items 2.02, 4.02 and 5.02 has a
    documented signed return after the filing in large US stocks since 2010 (Ben-Rephael et al., 2010-2018: most of
    the move comes before the filing). Long-side leads: activist 13Ds (0 to 5 a year in the top 200), item 7.01
    (2005-2006 evidence only), reversal after marketed share offerings (5 to 20 a year, not separable by form code).
- **Chosen: no card.** Each candidate failed at least one of the batch's criteria (published support after its own
  sample, many bets on data the lab holds, cheap, not a variant of a rejected idea); the table is in
  `reports/weekly/2026-12-05-stock-batch.md`. H037's ten-session neighbour was weighed and not carded: rerun on the
  same 2017-2021 top 200 it would score its t of 2.30 again, under the hurdle of 3 for an idea noticed in data, so G2
  would reject it by construction and the trial would only raise the bar.
- **Nothing tested, nothing built.** No code, no trial, no lockbox look; the ledger still holds 214 counted trials
  and 8 looks, and `STRATEGY_REGISTRY.md`, regenerated, is unchanged. No download.
- **The bar in numbers** (from H037's report, for "Toward a proven rule"): beating 95% of its twins needed about
  +1.5% a year over their mean (twins' 95th percentile +7.48% against a mean of +5.98%), about 10 bp per report over
  2,829 reports; its alpha (+1.79%, t 0.59) had a standard error of about 3% a year, so t 2 needed about 6% a year,
  about 40 bp per report.
- **For the owner, data only** (each download his yes): longer survivorship-free stock history (the biggest lever; no
  free source known; university databases under academic-use terms he would check); SEC XBRL company figures (about
  100 to 150 MB for 2016-2026, estimate) and the SEC insider-transaction files (about 350 MB), which would open two
  contested ideas, not recommended now.
- **One test fixed (test only).** The full suite, run before the merge, found
  `tests/test_stock_runner.py::test_fund_reports_render_exactly_as_committed` failing on main as it stood (84d2ab4):
  it reads every JSON in `research/reports/H*/` as a report, and since H037's report was committed (50d2a75) one of
  them is the spread table the stock runner keeps beside a stock report (`half_spread_bps_stocks.to2021.json`). The
  test now skips that file by its name in the runner. No code, gate or report changed. Suite: 2,321 passed, 1
  skipped.

## 2026-12-04 (night) to 2026-12-05: options batch 1: cards O01 and O02, and the shadow options bot

On the owner's request of 2026-12-04 evening ("a separate one that trades options based on the most likely to win
strategy that we researched ... shuffle data, make sure not to backtest, all of the rules and stuff"), by the side
session "options-bot". Write-up: `reports/options/2026-12-06.md`.
- **Order of work, each step committed before the next:** the brief and the owner's fence yes (4d9f144, "Yes, allow
  it", 20:31 Pacific, relayed by the parent session), three literature scouts (same commit), cards O01 and O02 before
  any options data (02eb45f), the interface SPEC (3a4af57), the owner's "continue your work and accept everything"
  (8bdfc48, read as: finish, test, review, merge at a safe hour; no push, no order, no spending, no scheduled-job
  definition change), one card clarification before any data (6e2113a: the decision moment is when the reads have
  returned, plus 5 seconds for the clocks; no trading rule changed), then code.
- **Notes** (`research/papers/2026-12-04-options-*.md`): index put-writing WEAKENED (gross premium 1986-2015; PUT
  lagged the index after 2015; Dew-Becker and Giglio: index option alphas near zero for 15 years; nothing published
  after costs; beta about 0.55); covered calls WEAKENED; spreads CONTESTED; short-term option buying loses (ALIVE);
  the premium accrues overnight (Muravyev and Ni, ALIVE); 0DTE inside the day CONTESTED; take-profit CONTESTED, stops
  DEAD as a source of return. Alpaca: no historical option quotes, free quotes modified, fees about $0.13-0.14 a
  contract round trip.
- **Cards** (`research/drafts/options-1/`): O01 the weekly at-the-money SPY put (WPUT on SPY), t hurdle 2.0, 2.84 at
  each of ten yearly checkpoints; O02 the one-session at-the-money SPY put, t hurdle 3.0, 3.64. Both fully
  cash-secured on $100,000 of pretend money (one contract), fills at the bid and ask of the free quotes plus Alpaca's
  fees, no early exits, a control holding SPY at the put's Black-Scholes delta plus T-bills, four neighbours each
  tracked live (O01's include the owner's exits: take profit at half the credit, stop at twice it), kill rules A, C,
  K, X, E, F. Registered in the ledger as CARD (two status rows each: the ledger's upsert writes "card registered"
  and the explicit registration wrote the longer reason; cosmetic). No trial and no lockbox look: there is no
  backtest. The week's cards: R001, H037, O01, O02 (four of six). The control's dividend yield was set by the lead
  to SPY's measured trailing 1.04% (lab data) before the commit.
- **Forward test arithmetic (T0, from published T1 numbers):** at PUT's long-run gross alpha (2.4% a year) and WPUT's
  residual noise (5.5% a year), O01 needs about 21 years to a t of 2 against its control and 42 to 2.84; O02 can be
  proven within its ten checkpoints only if its one-session premium is large (implied over realized volatility above
  about 1.06). The bot stays UNPROVEN; costs (rule K) and plumbing are what it measures fast.
- **Build:** `qlab/optionsbot/` (pure engine, clock, provider through the fence, ledger, bot, messages, runner, CLI),
  `config/optionsbot.yaml` (the cards' params exactly; fingerprints sealed), the fund tick's `_options_bot` hook after
  `_stock_bot`, `docs/OPTIONS-BOT.md`, an OPERATIONS.md section. The data fence admits exactly three more market-data
  paths (options chain, option snapshots, option trades) with OCC symbols checked; trading paths still refused (test).
- **Checks:** a blind tester wrote 521 tests from the SPEC and the cards alone (110 of 112 planted faults caught; the
  two left are equivalent); they caught a report-only look-ahead in the early-exercise note and the missing PAPER
  label (fixed). An independent review (`research/audits/options-bot-review.md`): no blockers; SPY dividends would
  probably never have reached the controls (fixed: the lab's daily SPY file is the record) and a stale doc line
  (fixed). The nightly backup now copies the options ledger (optional until it exists). Options tests 666; whole suite
  2,990 passed, 1 skipped.
- **First read of options data** (after the cards; `research/drafts/options-1/FIRST-READ.md`): the fence and provider
  work; 707 SPY puts in one page; each book's what-if choice on Friday's last quotes matches its card; a $4.059 bid
  shows the free quotes are altered. No bulk history was downloaded (no historical quotes exist; a replay would only
  give a backtest number).
- **Merged** into this folder on Saturday 2026-12-05 at 00:53:47 Pacific by fast-forward, with the fund tick's and the
  stock bot's locks held (0.05 s). First live session Monday 2026-12-07; first decision 15:45 New York.

## 2026-12-11 (after the close): weekly sprint, run Friday as the sprint of 12-12; four cards rejected, O03 registered

- **Brief and words.** The parent session's brief (the owner's ideas: carry, forced flows, trend, option selling with
  the tail modelled, signal stacking, plus the queued exits), with step 0's trading-day and one-sprint checks waived
  and its own stopping rule (usage under half a weekly window; never past Monday 04:30), which this run read as
  replacing the 150-minute limit, as on 12-04. Started 14:25 Pacific after both bots' last step; `var/SPRINT_RUNNING`
  written then. In the sprint's own chat the owner added "do deeper research ... i want something that works!", and
  answered "Yes, all of it" to small free downloads and "Keep 6" to the cap (research/drafts/slate-4/APPROVED.md).
- **Cap.** O01 and O02 were registered 2026-12-05 05:55 UTC (Friday 12-04 21:55 Pacific) and counted in that week's
  four (R001, H037, O01, O02). This week (12-07 to 12-13): H038, H039, H040, H041, O03: five of six.
- **Checks.** Data refresh: all series usable (FRED's DTB3 cross-check timed out, as before). Suite passed before any
  change. Bank check passed; no incident waited.
- **Live week.** Fund bots flat; critic `research/reviews/review-2026-12-11.md` (H004 above its range from the 11-20 to
  11-30 rally; the rest inside). D09: 10 of 10 clean, -3.9% vs control -2.5% (16th percentile of its range), live p
  0.87, costs 0.88x model over 19 buys, decisions done by 15:49:07. Options bot: 5 of 5 clean; O02 four cycles, lead
  +0.231%; O01's first sale 12-11 (705 put, $8.20); quote ages at decisions median 0.6-1.6 s, traded contracts 0.4-13.3
  s, none after the moment; free trades about 15 minutes old; fill checks 43 of 44 (O02.n2's 12-07 sale at $0.22 above
  every trade, $0.17-0.21). The 116 bp stand-in gap of 12-09 was a real late rally. The lid closed 13:31-13:50 Pacific
  on 12-11; the stock bot's REFRESH caught up with CHECK. Bank: B033, B034 (open, strict-xfail regression tests in
  tests/test_bank_open_fixes.py), W005, W006 (noise); W001-W004 at 10 sessions; tests/test_bank.py now allows open fixes.
- **Reading** (five scouts; notes `research/papers/2026-12-11-*`): carry (published = long-short futures, Sharpe 1.2;
  long-only slope timing WEAKENED); trend after H022 (all long-only filters one family; DEAD for return, ALIVE for
  drawdowns; relative momentum close to H026); stacking (no net Sharpe 2+ on record for long-only unlevered ETF
  trading; long/flat rules on one market correlate at least sqrt(p1 p2)); option selling with the tail (Cboe's
  strategy indexes paid, terms bar AI use: not downloaded; VIX timing CONTESTED; model labels); strongest untested
  effects (dividend-payment days ALIVE but needs pay dates; the rest t about 1.3-2.2 on lab data or rescues).
- **Downloaded:** FRED T10Y3M, 186,905 bytes (data/reference/fred; DATA.md). No Cboe file; no ETF bars.
- **Cards** (df503a2, before any run; registered 23:17 UTC; memory checked on each card): H038 the owner's exits on SPY
  (t 3.0); H039 IEF while T10Y3M > 0 (t 2.0); H040 monthly ATM put-writing modelled from SPY and VIX (A1 VIX/1.15, A2
  skew 1.18/1.39, A3 Black-Scholes q 1.8%, A4 half-spreads 3.6/6.95/14.3% of price, A5 monthly roll held to expiry,
  A6 fully secured, A7 T-bill cash, A8 daily marks, A9 as a fund), sold only while SPY is above its ten-month average
  (t 3.0; the overlap with H022's signal stated); H041 the stack of the three at fixed equal-risk shares from published
  volatilities (20.8/48.0/31.2%). SPEC 73f32a6. O03 (forward-only weekly put spread for the options bot; t 3.0, 3.64 a
  checkpoint) committed and registered later the same afternoon.
- **Build:** a builder (slate4 classes, qlab/research/putmodel.py, 40 tests) and a blind tester (93 cases from the
  cards and SPEC alone; 12 planted misreadings caught) that found two disagreements in the lead's classes (H038's
  first decision follows the fund's first close; the stack's defaults are the card's baseline), fixed before any run.
  Feasibility from positions: H038 83 trades, H039 7, H040 22, H041 80 (H039 and H040 under G1's 60: the lead's miss
  for H040; a lesson recorded). Code 7d02c9e; whole suite exit 0.
- **Results** (pre-lockbox, after costs, over cash), all REJECTED: H038 +7.39%, Sharpe 0.54, t 3.04, twins p 0.450,
  alpha +2.27% t 1.35, worst fall 47% (G3, G8, G9); H039 +3.11%, t 2.35, 7 trades, twins p 0.743, alpha -0.26% (G1,
  G3, G8, G9); H040 +4.88%, t 3.31, 22 trades, twins p 0.287, alpha over always selling +1.60% t 1.24 (G1, G3, G8,
  G9; neighbours: the put spread +4.39% t 3.88, 5% below +1.62%, model numbers); H041 +4.57%, Sharpe 0.91, t 4.35, 95%
  of years up, worst fall 12.5%, twins p 0.714, alpha +0.92% t 1.23 (G3, G8). Batch false-discovery check q 0.743 each.
- **A bug, fixed.** The first run of H039 and H041 (15:59) gave nan: FRED's T10Y3M has no value on bond holidays
  (Columbus Day, Veterans Day) and was exactly 0.00 on 7 sessions; the engine computes a return for every panel column,
  and 0 x NaN is NaN. Fixed in the stored data only (forward-filled onto NYSE sessions, the card's rule; exact 0.00
  stored as -0.000001); H039's decisions identical at all three thresholds; both rerun with --rerun (counted). The nan
  runs stay in the ledger. Ledger: 236 counted trials (22 new), 8 lockbox looks.
- **No card:** forced flows (L11 already tested the leveraged-ETF close; index effects and payment-day pressure need
  data the lab lacks; month-end is H004/H007), stand-alone trend (a rescue of H022), a sixth idea (none strong enough).
- **Lessons recorded** (research/memory/lessons.yaml): H041 (a premia stack's steadiness was diversification, not
  timing); H040 (count a regime rule's runs against G1 before carding it).

## 2026-12-11 (night): D09's paper stage built, reviewed and merged; D09 promoted from 2026-12-14; its Alpaca paper mirror on

Engineering, not research: no card, no trial, no lockbox look (the ledger stays at 236 counted trials, 8 looks). On the
owner's "right now" to when the paper stage should be built (about 16:35 Pacific). SPEC first (648ca9e), then a
builder, a blind tester (241 tests, 60 planted mutants) and an independent review (old and new code identical in shadow
over 2026-11-19 to 12-03 on copies; 74 of 79 mutant variants killed; three faults fixed and the survivors tested).
Merged fast-forward at 22:33:28 (a1e6d51). On his yes at about 23:15: promoted (stage event 1, effective at the
decision of 2026-12-14) and, after `mirror-check` passed, the Alpaca paper mirror switched on (8fd343e). D09's rule,
params and fingerprint (60019a4486f13fcd) are unchanged; it stays UNPROVEN, and the paper stage tests the order path,
not the edge. Bank: B035 opened (an older shadow-book flaw found by the blind tests). Details in PROJECT_STATUS
"2026-12-11 (night)".

## 2026-12-12 (morning): a stacking claim checked on coin flips; no card

A method check, not a hypothesis: no card, no trial, no lockbox look (ledger unchanged at 236 counted trials, 8 looks).
The owner sent a trader's short video claiming a Sharpe of 2.77 (50 of 59 months up) from 23 signals with an average
correlation of 0.13, by "find signals that work a little on their own, make sure they don't move together, size them
and stack them", and asked for it to be built on with the lab's findings. The recipe was run exactly as written on
2,000 coin-flip on/off switches on the 21 funds, long-only, 1.5 bp a switch, pre-lockbox data only
(`research/drafts/stack-reel/`, fixed seeds, 20 runs): on the pick years (2007-04 to 2014-06) the 23-stack showed a
Sharpe of 2.98 (5 stacked 2.52, 10 stacked 2.79), average correlation 0.08 and 79% of months up, and beat all 500 of
its time-shifted twins; after (2014-07 to 2021-12) 0.90, no better than its twins (p 0.46 to 0.90) and the same as 23
unpicked coin flips (0.87), which is plain diversification across the funds. Lesson recorded on H041. No stack card:
the untested fund signals with published support are three (H041's situation again), and over the stock gates'
pre-lockbox span SPY itself reaches a t of only 2.27 (Sharpe 0.95, 5.75 years). Two owner decisions would give a stack
a fair test: long-short paper research (PROJECT_STATUS Needs you 00g) and longer stock history (00d).

## 2026-12-12 (midday): gates v2 in the code; its fund and stock noise tests pass; Stack 1 carded (H042)

A gate change, made on the owner's yes ("Yes, switch to v2 (Recommended)", about 09:55 Pacific; his words in
`research/drafts/stack-1/APPROVED.md`, the proposal in `RULES-V2.md` beside it). No trial and no lockbox look (the
ledger stays at 236 counted trials, 8 looks).
- **What v2 is.** A new card opts in with `gates: v2` in its header; a card without the field is judged by v1, as
  every card before it was, and every past verdict stands. v2 changes two gates and nothing else: G2 passes on a
  positive mean after costs, with no t-hurdle (the t is still shown), and G8 (alpha t >= 2) is computed and shown but
  never decides. G3 (the coin-flip twins), G4, G5, G6, G7, G9, G10 and the lockbox are v1's, threshold for threshold.
  Why: the evidence in `RULES-V2.md`. On the saved noise runs, the t-hurdle and the alpha test added almost nothing
  that the twins did not already catch (no-edge stock rules: G3 alone passed 4.0%, all six gates 0.5%), while the
  t >= 3 hurdle needs decades of data for the edges published research supports.
- **Code.** e268fcb and 54dd110 (`gates.pre_lockbox_funds`, `pre_lockbox_stocks(..., gates_version)`, the card
  field, both runners, `qlab noise-test --gates v2`; 66 new tests; v1 output checked identical to the code before the
  change on 400 random and nonsense inputs and on both runners end to end). Merged fast-forward at 12:20:33 Pacific
  (Saturday, no bot running).
- **Fresh noise tests, limit 5%** (code 54dd110):
  - Funds: **3 of 200** no-edge fund strategies passed every counted gate (1.5%). By gate: G1 100%, G2 78.5%, G3
    1.5%, G4 71%, G5 29%; G8 (shown) 0.5%. `research/reports/noise_test_v2.md`.
  - Stocks: **6 of 200** no-edge stock rules (3.0%; data de873612d989, 100 stock-swap twins each). By gate: G1 100%,
    G2 97.5%, G3 4.0%, G4 91%, G5 32%; G8 (shown) 0.5%. Ledger verdict row NOISE-STOCKS-V2 (PASS), not trials.
    `research/reports/noise_test_stocks_v2.md`.
  - Stacks: to run once Stack 1's code is merged (`qlab noise-test --stacks`). Until it passes, no card is judged by
    v2.
- **Stack 1 (H042)**, committed before any data run (b6671ce): eleven published cross-asset fund signals whose data
  the lab holds (XA01, XA02, XA03, XA05, XA08, XA09, XA11, XA14, XA15, XA20, XA23), 27 funds (the 21 plus USO, DBA,
  UUP, FXY, TIP and BWX, downloaded on the owner's yes; FRED's Treasury yields were unreachable, so XA10 is out), fixed
  equal-risk shares, a 0.25% band, 10 bp a side on the six new funds, scored 2007-11-01 to 2021-12-31, judged by v2.
  Its tombstone: if it fails, Stack 1 stops; no second public-signal fund stack is tried.

## 2026-12-12 (afternoon): Stack 1 (H042) built, tested and rejected; Stack 1 stops

- **The stack noise test passed:** 2 of 200 no-edge stacks (1.0%; code a5f8c47, 01008e4). With funds (1.5%) and
  stocks (3.0%), gates v2 is in force for new cards. The test's chance stacks were changed before its first official
  run, on the independent review's finding that the first version leaned toward passing
  (`research/audits/h042-build-review.md`, SHOULD FIX 1): each sleeve now holds the card's own decisions moved in time.
  G3 alone passed only 1.0% of them, so for stack-shaped strategies the twin test was stricter than its nominal 5%.
- **Build trail.**
  - Builder: 0663ec5 (from 16f1c83).
  - Blind tests from the card alone: 66, 32b11da. Their own misreadings were fixed in 2e3fa61; the rules are unchanged.
  - Independent review: 46ab19c. No blocker; its findings were fixed in 2f3c886.
  - Pre-run checks: `research/drafts/stack-1/PRE-RUN.md`, including XA09's scale check, ok.
  - Full suite: 3,682 tests, 0 failures. Merged fast-forward at 13:43:08 Pacific.
- **H042, the one counted run** (13:45 Pacific, code 01008e4, data 8e1dda4fb79a, 2007-11-01 to 2021-12-31):
  **REJECTED, failed G3 and G9, and G10 fails too.**

  | | Result |
  |---|---|
  | Return over cash after costs | +4.70% a year (costs 0.13% a year) |
  | Sharpe | 0.51 |
  | t | 2.15 |
  | Years up | 80% |
  | Worst drawdown | 26.4% (2008: -12.3%) |
  | Coin-flip twins (the same holdings, shifted in time) | made 4.53% on average; the stack beat 58.5% of them, p 0.416 |
  | Alpha against SPY and IEF (shown, not a gate in v2) | -1.60% a year, t -1.98 |
  | Deflated Sharpe | 0.571 (needs 0.95) |

  - All four neighbours were positive and close: equal capital 5.34%, with the nine CONTESTED signals 5.34%, monthly
    rebalancing 4.49%, without the six added ETFs 5.99%.
  - G4, G5 and G6 passed.
  - Trials 240 to 244: the baseline and four neighbours. The ledger now holds 241 counted trials and 8 looks.
- **What it means.** The eleven published signals, fixed before any result, earned their return by being invested in
  a diversified mix, not by when they held it. A plain SPY and IEF mix did a little better. This is the third time
  (H041, then the reel check, now H042) that a diversified fund mix looked steady for that reason alone.
- **By the card's Tombstone and PLAN step 6, Stack 1 stops.** No second public-signal fund stack is built, no sleeve or
  weight is changed, and the lockbox stays closed. There is no stack bot. The running bots carry on unchanged:
  - D09's paper stage starts Monday 2026-12-14;
  - the options bot and the fund bots stay in shadow.
  - Lesson recorded (`research/memory/lessons.yaml`, H042).

## 2026-12-12 (evening): Stack 2 (H043, long-short stocks) built, tested and rejected; its shadow bot is being built

- **What the owner asked.** His words are in `research/drafts/stack-2/APPROVED.md`:
  - long-short paper research (Needs you 00g), approved;
  - Stack 2: long the top picks, short the bottom, mixing published signals with new ideas, by Stack 1's process;
  - a shadow bot of it, whatever the test says.
- **His answers:**
  - Stack 2 takes one of next week's six card slots;
  - the two SEC signals are dropped, so the bot needs no new daily download.
- **The card, H043**, committed before any data run (23ce770). Two amendments came later, also before any result:
  - 953c224: the volume check; Yahoo's XLRE-distribution scaling of XLF corrected;
  - Amendment 2: neighbour 1's reading.
- **The stack.** Nine sleeves at 1/9 on the monthly top 200: SP06, SP11, SP12, SP19, SP27 and SE05, plus three new ones,
  N1 cross-asset catch-up, N2 sector-ETF flow reversal and N3 attention fade.
  - Each sleeve is long its top fifth and short its bottom fifth, beta-neutral.
  - Costs: conventions 1.4, plus a borrow fee of 1% a year and no interest on short proceeds.
  - 200 spell-preserving random-stock twins; scored 2017-02-01 to 2021-12-31.
- **The build.**
  - Two builders working to a written contract.
  - 125 blind tests from the card, which caught all 102 misreadings planted to check them.
  - An independent review found one blocker: G0's blanking of `split`. It was fixed before any run.
  - Full suite: 3,966 passed. Merged at 19:36:08 Pacific.
- **The long-short noise test passed: 0 of 200 chance stacks** (60f8763). G3 alone passed 5.5% of them, as built.
- **H043, the one counted run** (code 60f8763, data 667abe41b64a): **REJECTED, failing G2, G3, G4, G5, G6, G7 and G9;
  G10 fails too.**

  | | Result |
  |---|---|
  | Before costs | +0.15% a year |
  | After costs | -0.49% a year (trading 0.22%, borrow 0.20%, no rebate 0.22%) |
  | Sharpe | -0.26 (t -0.63) |
  | Beta | 0.01 |
  | Twins | p 0.363: the stack beat 64% of them; the average twin made -0.62% |
  | Halves | +0.34% (2017-2019), -1.69% (2020-2021) |

  - Neighbours ranged from -0.93% to +0.32%; the six published sleeves alone made +0.32%.
  - Sleeves alone (reported only): SE05 +1.74%, SP11 +0.56%, the new ideas worst (N2 -5.51%, N1 -2.90%, N3
    -0.68%).
  - Trials 245 to 249; the ledger now holds 246 counted trials and 8 looks. Lesson recorded.
- **What it means.** With the market taken out, the signals showed no information in large caps after costs. Stack 2
  stops by its Tombstone: no second long-short stock stack, no lockbox look.
- **The shadow bot** is being built and reviewed. As the owner asked, it will run the card's frozen rules in shadow,
  labelled UNPROVEN. It merges only after D09's first paper CHECK on Monday, or on Tuesday morning.

## 2026-12-13 (morning): Stack 3 chosen by a written score and carded (H044, the Halloween effect on five equity funds)

- **What the owner asked** (`research/drafts/stack-3/APPROVED.md`):
  - Stack 3, tested today, start to finish;
  - "the highest HONEST chance of passing the lab's gates", chosen before any return is computed;
  - if the best candidate needs data the lab lacks, stop and say what it needs.
- **The deciding fact: gate G9.** From the ledger's own trial Sharpe ratios and `stats.dsr`
  (`research/drafts/stack-3/power/g9_hurdle.out.txt`):
  - on the five years of stock data (2017-2021), G9 needs a yearly Sharpe of 1.27 to 1.70, depending on the family;
  - on fund windows of 20 to 29 years it needs 0.53 to 0.90.

  Long-only stock portfolios are expected near 0.4 to 0.6, so every stock candidate scores under 1%.
- **Eight candidates scored** on evidence after publication, edge after costs, data held and power (the card's notes).
  - Best that the lab can test: **the Halloween effect** (own equity funds November to April, cash May to October), at
    about 3%.
  - Its only rival is a slow stock anomaly over a long survivorship-free history, at about 3-5%. That needs pre-2016
    stock prices the lab does not have, and it is not clearly better.
  - Dividend month (SE05) and low volatility (SP19) were ruled out as fair picks: their 2017-2021 results were seen
    as H043 sleeves.
- **The card, H044** (b7f48dd), committed before any data run:
  - SPY, DIA, QQQ, IWM and EFA at 1/5 each, every session from November to April; cash otherwise;
  - scored 2001-08-27 to 2021-12-31 (EFA's first close; 20 full seasons and November-December 2021; 105 trades);
  - gates v2, the standard time-shift twins, family calendar_behavioural (G9 bar: Sharpe 0.72);
  - neighbours: EEM added, SPY only, October-April, November-March;
  - its own noise test before the counted run;
  - Tombstone: if it fails, Stack 3 stops.
- **Power** (simulated on made-up prices at the papers' 37-country size; `power/h044_power.out.txt`):
  - G3 passes about 30% of the time, G9 13%, both 8%;
  - with no effect, 0.7%.
- **Data read:** only fund start dates, session counts and coverage of closes. No lab return was computed.
- **Slots and build:** the card takes a slot of the 12-19 sprint, which may now start at most four cards. Build
  contract e21602c; builder and blind tester started in separate worktrees.

## 2026-12-13 (morning): Stack 3 (H044, the Halloween effect) built, tested and rejected; Stack 3 stops

- **The build.** It used the build contract (e21602c) and two workers in separate worktrees.
  - The builder wrote 90 tests.
  - The blind tester wrote 205 tests from the card alone. All passed on the build at the first run.
  - 24 mistakes planted in the build one at a time were all caught.
- **Amendment 1** (71eae92, before any data run): the readings both reached apart.
  - Windows that start inside the season hold from their first session.
  - The October neighbour holds from 2001-10-01.
  - The noise test's twin seed and G9 count are as the counted run's.
  - Only a recording run writes the official noise file.
- **The independent review** (`research/audits/h044-build-review.md`): no blocker. Four findings, settled in dee399c
  and Amendment 2:
  - the ledger row is now recorded before the noise file;
  - a real leak is closed: chance rules' gate values beside their offsets would have given away H044's own mean by
    least squares, so rows now keep only passes;
  - a test that compared wall-clock time is fixed;
  - G9's real bar is written down: about 0.82 to 1.00, since the counted run counts the card's own five Sharpe ratios
    in the family's spread. The honest chance was corrected from about 3% to about 1% before the run.
- **Tests and merge.** Full suite 4,242 passed, 0 failed (on 71eae92). After the fixes, the H044 files and 44 related
  files: 2,397 passed, 0 failed. Main was fast-forwarded to 1232660 at 10:00:04 Pacific with no tick running.
- **The noise test passed: 0 of 200 chance rules** (25b931f; 10:00:15-10:00:54). By gate: G1, G2 and G4 100%, G3 3.0%,
  G5 74.5%, G9 0%. Ledger row NOISE-H044 PASS, not a trial.
- **H044, the one counted run** (10:01:20-10:01:22, code 25b931f, card 68751b572bdd): **REJECTED, failing G3 and G9.**
  - +7.20% a year over cash after costs (+7.23% before), Sharpe 0.51, t 2.55, invested 49% of the time.
  - 105 trades, 79% winners, 76% of years up, worst drawdown 37.6% (the winter of 2008-09).
  - Development +6.51%, validation +8.87%; after the last out-of-sample test (2017-05 on) +8.29%.
  - Twins p 0.0775: it made 7.13% where the average twin made 4.79% and the top 5% made 7.44% or more.
  - Deflated Sharpe 0.744 with 11 trials in the family.
  - Neighbours all positive: EEM added 7.61%, SPY only (1993-2021) 6.73%, October-April 8.92%, November-March 4.79%.
  - Alpha against SPY and EFA +2.49% a year, t 1.13 (reported only).
  - Trials 250 to 254; the ledger now holds 251 counted trials and 8 looks. Lesson recorded.
- **What it means.**
  - The seasonal tilt showed at about its published size: a Sharpe of 0.51 against the 0.48 the card expected.
  - Twenty seasons cannot tell it from a lucky six-month window, and its Sharpe is far below what G9 asks.
  - Stack 3 stops by its Tombstone: no second Halloween card, no lockbox look. H016's idea is closed by this verdict.

## 2026-12-14 (afternoon): the stack bot merged and switched on (an engineering note; no research run)

- **Why now.** The owner asked on 2026-12-12 for Stack 2's shadow bot "WHATEVER THE TEST SAYS", merged only with no
  tick running and never 12:20-14:00 Pacific (`research/drafts/stack-2/APPROVED.md`). The bot's spec put the merge
  after D09's first paper CHECK (BOT-SPEC-DECISIONS item 7).
- **D09's first paper day was read first** and was clean: every phase, CHECK, the paper book equal to the shadow book,
  11 clean sessions in a row. The Alpaca paper mirror's two closing-auction buys expired unfilled at Alpaca, which the
  paper spec expects of paper `cls` orders (A6). They are reported, not warned about; the lab's own book is the record.
- **The merge.** `stack-2-bot-int` was rebased onto 4ae900f (B037 and Stack 3; no conflict), giving ef438dd. All 89
  test files passed there: 4,529 tests, 0 failed. Main was fast-forwarded at 15:19:57 Pacific holding the bots' locks
  (0.09 s); the next tick exited 0.
- **Switched on** (faef669, 15:34:49): `enabled: true`, plus one test that no longer pins the operator's switch
  (277 bot and tick tests passed with the switch on). Fingerprint 8b8a12fbec213b0b and the card's sha256 are unchanged.
  The evening review's task text got its four prepared edits, so its note carries the bot's one line.
- **What it is and is not.** A pretend $10,000 long-short book on H043's frozen rules beside a coin-flip control,
  labelled UNPROVEN because H043 was rejected (-0.49% a year after costs, twins p 0.363). Its live results are forward
  evidence only; nothing in its rules changes because of them. First run after the close of 2026-12-15; first fills at
  the open of 2026-12-16.

## 2026-12-16: the research loop audited (read-only; no research run, no trial)

- **Why.** The owner asked for the loop to learn from each week, not only test new ideas, without loosening any gate.
  His words are in `research/drafts/loop-v2/README.md`. The work used a backup copy of the ledger (10:15 Pacific); no
  strategy was run and nothing live was touched.
- **The record.** 75 ideas, 251 counted trials and 8 lockbox looks. 67 failed; H004 and H007 passed everything.
- **Why the 67 failed.** Each card was put in the first group whose question it fails, in a fixed order written before
  counting (`FAILURES.md`):

  | Why it failed | Cards |
  |---|---:|
  | No better than its coin-flip twins | 28 |
  | No edge even before costs | 23 |
  | Too little data to reach its t hurdle | 8 |
  | Costs | 6 |
  | Market exposure | 1 |
  | G9 alone (H023) | 1 |

  - Each card is judged on the numbers of the look where it failed. 62 failed in the backtest. 5 failed on data they
    had never seen: H005, D06, D08 and D09 on the held-back years, and R001 on fresh stocks.
  - Nine of the 28 twins failures had cleared their own t hurdle.
  - The 8 power failures would need 45 to 103 years of data at their measured size.
- **Checked.** An independent agent recounted every card from the ledger copy before seeing these numbers, and all 67
  groups matched. Its review also made these changes:
  - Held-back looks are now handled the same way for H005 and the league finals.
  - Plan item 4 no longer lets a checkpoint change a label by itself. That could have reopened the rejected H043
    without the owner. Checkpoints now only ask him, as D09's plan does.
  - The yes must name the change to the sprint's checklist.
- **G9's bar for a new card today** (the lab's own `stats.dsr`; `g9_bars.out.txt`), as an annual Sharpe ratio:
  - 0.53 in a new family on 29 years of fund data, and 1.27 on the 5 years of stock data;
  - 0.84 in event_risk_premium, 1.08 in forecast_combination, and about 2.2 to 2.3 in liquidity_provision and
    intraday_momentum.
  - The spread of a family's trial Sharpe ratios, more than the count, sets the bar. That only makes G9 stricter, so it
    is left as it is.
- **The audit** (`AUDIT.md`) found these gaps in how the record feeds back:
  - The graveyard gives codes, not reasons.
  - There is no standard power check (only H044 had one, and it forecast H044's failure).
  - `family` is free text, although G9 counts by it.
  - The critic does not read the options bot or the stack bot.
  - H004, H007 and the stack bot have no evidence checkpoints.
  - Flags become lessons without their answers.
  - Build-review findings are not carried forward.
  - The bank covers D09 only.
- **The plan** (`PLAN.md`, proposed, not built):
  1. a failure scorecard each sprint must read;
  2. a power check before any card;
  3. a family budget;
  4. a weekly reading of every live bot with checkpoints fixed in advance;
  5. build lessons carried forward.

  All of it costs $0, takes about 14 to 20 hours of build, and changes no gate. It waits for the owner's yes, after
  his final on 12-18. **No rejected card is reopened.**

## 2026-12-16 (evening): loop v2 built, on the owner's yes (no gate changed, no card run)

- **His words.** Asked "Build the five loop upgrades after your 61A final?", he answered "No, do it tonight after it is
  done" (`research/drafts/loop-v2/APPROVED.md`). The build started at 14:05 Pacific, after the bots' after-close steps.
- **What a sprint has now** (all read-only except the refusal, which writes nothing):
  - `qlab memory scorecard`: last week's failures and why, the counts for all weeks, G9's bar for a new card in each
    family, the ideas the power check refused, the checkpoints coming due, and the critic's flags with no answer.
    `qlab memory failures` and `qlab memory families` give its parts; the registry has a "Why (group)" column.
  - `qlab power CARD --edge <percent a year>`: if the card's published edge were real, how often it would pass G2, G3
    and G9 together on the lab's data. It runs the card's own rule on made-up prices only. A stock card is judged on G9
    alone, from its published Sharpe ratio. Below 50% the card is not run; `--refuse` records the idea in
    `research/memory/not-judgeable.yaml`, never in the ledger.
  - New cards (any but H001 to H044) need a family from `research/memory/families.yaml` (18 families) or a reviewed
    `new_family` reason, and a `power:` block from a full check. `qlab research run` refuses, with nothing recorded, a
    card that the data cannot judge, or a third new card in one family in a calendar month.
  - `qlab critic` reads every live bot: the fund bots, D09, the options bot (O01, O02) and the stack bot.
    `research/bank/checkpoints.yaml` fixes each bot's yearly checkpoints, and new plans for H004, H007 and the stack bot
    are copied from D09's, with no live result used. A checkpoint only asks the owner. A flag is answered with an
    `Answer:` lesson, and the critic does not repeat a flag whose words have not changed.
  - `research/memory/build-lessons.md`: 27 lessons from past reviews, ticked by every build and every review.
- **How it was built.** Four builders in separate copies of the lab, two testers who wrote tests from the spec alone,
  and an independent review. The spec's "Answers" record every point that was open and how it was settled.
- **What the build found on the way.**
  - The spec's made-up prices replayed real results. With no edge planted, H017 (a price rule) beat its twins in about
    24 of 30 draws, and H001 and H012 (night/day rules) in 35 and 25 of 40. Random signs on each move, and one shared
    night/day mean (after the interest booked on nights), brought both to about the 5% a coin flip gives.
  - H001's kind of card needs an edge of about 10% a year to be judgeable (p_all 0.675 at 10%, 0.025 at 5%): it trades
    every session, and the lab's costs take most of a small overnight edge.
  - December 2026 already holds 3 forecast_combination and 4 volatility_risk_premium cards (league, options and stack
    cards count too), so those families take no new card before January.
  - The review found no breach of the rules, and three ways a new card could slip past the new refusals: an empty
    ledger, a power block from a trial run, and an unfinished card that stopped the others from loading. All were
    fixed and tested.
- **Older than this build, for the owner** (not changed): `gates.py` reads a twins p-value of exactly 0.0 as missing,
  so a night/day edge with a t above about 8.3 fails G3. Fixing it would be a gate change.
- **Tests.** The whole suite passed twice: before the review fixes, and on the final code (5,020 passed, 4 skipped,
  5 expected failures, in 71 minutes). Its only warnings are the same 7 number warnings from an older H043 test.
- **Pushed** on his "Yes, push" (about 17:45 Pacific; `research/drafts/loop-v2/APPROVED.md`): main from 3a4e9f3 as a
  fast-forward, with the loop audit, the build, its tests and this note. The `loop-v2` branches stay local.

## 2026-12-18 (night): a trading reel's "trend-pullback buy-stop" rules, checked with coin flips (a side note, not a lab trial)

- **What.** An Instagram reel (posted 2026-10-13) sold a daily, long-only "trend-pullback buy-stop" system: a buy stop
  just above a down day's high when three moving averages are stacked and volatility is calm, a stop just below its
  low and a target of twice the risk. Its evidence was a balance curve "since 2017", with no trade count, costs or
  held-back years.
- **The check** (a side chat; files in `~/Desktop/Claude/coinflip-lab/reels/2026-12-18-pullback-reel/`). His entry and
  exit rules exactly, but on **coin-flip signal days**, on the lab's 27 cached funds, 2,000 runs a fund, 1% risk a
  trade, the lab's costs, every same-day tie counted against the trade. The reel's own signal was never computed, so
  the idea is not spent. Nothing was written to the lab or the ledger, and nothing from 2022 on was read.
- **Result.** In 2017-2021 the coin flips made money on SPY, QQQ, XLK and DIA (median +3.9% a year on SPY at 1% risk;
  +7.5% at 2% risk, about the slope of his curve). Over each fund's full history to 2021 they made about nothing on
  every stock fund (SPY +0.0% a year, win rate about 40%) while just holding SPY, QQQ, XLK, DIA, IWM or GLD made 8-11%
  a year; with each fund's own rise taken out they lost on all 27, and at double costs every fund shown was below
  zero. **His curve is what random entries with his rules got from a strong market.** His filters would still have to
  beat coin flips like these over years with bad markets, which would be a counted trial (loop v2: a published source
  and a power check first).
- **Re-run that night** (2026-12-18, about 23:41 Pacific) from the saved script into a scratch folder: every number
  matched `results.json` (0 differences). No card, no trial, no ledger entry.

## 2026-12-19: weekly sprint (the first under loop v2); no card run; two ideas refused by the power check

- **Run.** Scheduled, unattended, Saturday from about 10:00 Pacific. Preflight: market closed (next session 12-21), no
  `var/SPRINT_RUNNING`, last write-up 2026-12-11 (eight days), tree clean. `var/SPRINT_RUNNING` written at the start.
  Not the first Saturday of the month: no monthly review.
- **Checks.** Data refresh: every series usable except T10Y3M, which the quality check always marks BAD (a spread
  goes negative) and which `data refresh` does not update (known). Bank check passed; no incident waited.
- **Live week.** Critic `research/reviews/review-2026-12-19.md`. Fund bots flat; D09 15 of 15 clean, paper book =
  shadow book 5 of 5, +0.77% vs control +3.38% (48th percentile of its range), live twins p 0.97; options bot 10 of 10
  clean, O01 lead -0.28% (1 cycle), O02 -0.29% (9); stack bot 3 sessions, -0.14% vs -0.11%.
- **H004's flag answered (lesson, 12-19).** Of +6.10% over 19 sessions, +4.97% is the night segment Fri 11-20 close to
  Mon 11-23 open, dated 11-23, which began before the promotion (2026-11-22 01:34 UTC). The rest is about +1.1%, inside
  -2.3% to +3.4%. `qlab.research.monitor.check_bot` counts sessions dated after the promotion day, night included. Fix
  entry B038 (open). Last week's "the rally, not a bug" was only half right.
- **Options bot dividend.** SPY ex-dividend 12-18, $2.337 (Alpaca: $2.34). At CLOSE_BOOK the daily file had the 12-18
  row with dividend 0, which the bot reads as no dividend for good; the refreshed file now shows 2.337 but nothing looks
  again; the ledger has no dividend event. Controls short about $100 each. Fix entry B039 (open). It is build lesson 13
  in a new form (a row that exists but is not yet complete).
- **Bank.** B038, B039 with strict-xfail regression tests in `tests/test_bank_open_fixes.py` (both fail today for the
  stated reason, checked with --runxfail). W001-W004 at 15 sessions; W003's source re-checked (latest commit still
  a2430f2 of 2026-09-07); W005 at 10 sessions: 95 fill checks, 84 pass, 7 fail, 4 unchecked; 6 of the 7 this week, all
  fills better than every trade (12-16 buy-backs at $0.02; four neighbour sales on 12-18). Not banked: O01.n4's stop of
  12-15 ($16.60 buy-back of an $8.20 sale) appears in no message (decisions messages list baselines only).
- **Reading.** `research/papers/2026-12-19-new-evidence-on-live-effects.md` (H004 CONTESTED, H007 ALIVE low confidence,
  short-dated ATM puts CONTESTED) and `2026-12-19-post-publication-sizes-for-fund-candidates.md` (Treasury maturity
  rotation +0.94%/yr walk-forward; lead-lag none after 2010; drift after releases none, FOMC bad-news stocks 2.5%/yr).
- **Power checks (200 sims, seed 0, made-up prices only).** Draft S5 cards in `research/drafts/slate-5/` (draft labels
  H045, H046; no card committed or registered), classes in `qlab/strategies/slate5.py` with leak tests
  (`tests/test_slate5_drafts.py`, 7 passed):
  - Treasury middle maturity (trend_following), edge 0.94%/yr: p_all 0.06 (G2 0.74, G3 0.13, G9 0.22); G1 fails
    (16 trades in 19.4 years). Refused, not-judgeable entry 1.
  - SPY 20 sessions after an FOMC day SPY fell (post_announcement_drift), edge 2.5%/yr taken whole as timing edge:
    p_all 0.21 (G2 0.785, G3 0.25, G9 0.37). Refused, entry 2.
  Memory checked before drafting: H022, H039, H007, H024, H027, H035; H005, H006, H023, H013.
- **Ledger.** Unchanged: no trial, no lockbox look. Cards this week: 0 of 6.
- **Tests.** Full suite on the final code: 5027 passed, 4 skipped, 7 xfailed (1:05:36) (the result is recorded there and in the commit).

## 2026-12-19 (afternoon): the overnight options research merged (three drafts; no card, no trial)

- **What.** The owner's pasted request of 12-18 (night): research selling options for the premium (the volatility risk
  premium), paper only, on its own branch, merging nothing that night. The record is
  `research/drafts/vrp-2027-01/README.md`; the scout's note is
  `research/papers/2026-12-19-option-premium-underlyings-calls-vix-futures.md`. No lab market data from 2022 on was
  read.
- **Drafts, none registered.** J1, half-size short VIX futures in contango: no data for a power check, and on
  published numbers far below the bar; not recommended. J2, the modelled monthly put only while VIX is above its
  one-year median: refused by `qlab power` (p_all 0.11 at the published 0.7% a year; G1 fails at any edge, 48 runs in
  29 years), `research/memory/not-judgeable.yaml` entry 3. J3, a monthly TLT put against its delta control, forward
  like O01: cannot be registered as written, because `qlab power` cannot check options cards.
- **Merge**, on his "Yes, merge it" (about 08:09 Pacific). Full suite on the branch as written (ad9647f): 5,020
  passed, 4 skipped, 5 expected failures (54 min). The weekly sprint then committed de2fa64, which changed three of
  the same files, so the branch was rebased onto it: this log keeps both entries in date order, the register keeps the
  sprint's refusals as entries 1 and 2 and J2's as entry 3, and `slate4.py` imports `slate5`, then `vrp_drafts` (its
  comment no longer says branch-only). The original commits stay on the local branch `vrp-research-overnight` (J2's
  power check ran on 7307014 there; 3d8faf6 after the rebase). Full suite on the rebased code (b93be73): 5,027 passed,
  4 skipped, 7 expected failures (63 min). Merged with this note as a fast-forward, with the bots' locks
  held. Not pushed.
- **Waits for the owner:** J3's path (an exception to the power-check rule for options cards, or a power check for
  them; or option history and a backtester), J1's data, registering anything in January, the Cboe licence question,
  any push.


## 2026-12-24 (night): the whole lab reviewed; thirteen plain bugs repaired

- **What.** The owner asked for a full review from 2026-11-21 to today, read-only, with a ranked fix list, and then:
  "After the report, fix only the bugs on the list that change no gate or threshold, on a branch, with the full suite
  run, and merge". The report and its register of 180 faults are his copies, in
  `~/Desktop/Claude/coinflip-lab/review/` (2026-12-24-full-review.md, 2026-12-24-bug-register.md).
- **What the review says, in short.** Nothing has been shown to beat a coin flip. The gates stop junk (at most 3% of
  fake rules pass), and nobody has measured how often they turn away a real edge. The fund cards sat an easier final
  exam than the stock rules. The weak part is everything around the testing: price files, alerts, and what the owner
  is told each day.
- **23 December, explained.** The daily download came back without the row of 12-22 and replaced good files. The fund
  bots refused all day, which was right, but the alert blamed "quotes". H004's coin, H007's coin and H004 (log only)
  were due that afternoon. That evening the file had 12-23 but still not 12-22, and the check looked at the last row
  only: one more such night would have put H004 in cash instead of the Treasury fund, with no alert.
- **Repaired** (details and tests in `research/bank/bank.yaml`; none changes a gate, a threshold, a bot's rule, its
  fills or its kill rules):
  - B038: the monitor counts from the first moment a bot could hold anything. H004 since promotion reads +1.02%
    (it showed +6.05%), its coin +0.21%, H007's coin +1.07%.
  - B039: the options bot looks back ten sessions for a dividend that arrived late and books it on its own date.
  - B033: the options week counts every book's fill checks.
  - B035: a stock with no official close is "not known", never a blank price that stops the next morning.
  - B040: a price download is compared with the stored file. Lost days are put back and a clearly worse file is
    refused, one fund at a time. The row of a day that is still going on is never stored. When one of the last 30
    sessions is still missing, a month-end bot works out its choice again with that day's price filled in (level with
    the day before, and 5% above and below it), and stands aside if any of them differs. `qlab status` no longer calls
    a file with a blank day "current".
  - B041: every refusal names its own cause; a message that fails is kept and sent later, marked late, and one that
    Discord refuses for good never holds up the others.
  - B042: D09's month-change download writes its record with each file, so the two cannot disagree.
  - B043: raw closes are never written over adjusted ones, and an empty answer never empties a stored file.
  - B044: the fund account pays a dividend only to who held the fund at the previous close, also when it comes late.
  - B045: a session with no run at all is booked and reported late.
  - B046: a broken program file raises one alert instead of silence.
  - B047: after the close the download goes on until every fund has its price, or 50 minutes have passed.
  - B048: wrong words (D09's label, the critic's stage, a two-day move shown as one, a line cut off every day).
- **One change in when a bot acts, by design:** the month-end bots' 30-session check in B040. It can make a bot skip a
  purchase or a sale, and then it says so. It never stops a rule that reads only the calendar, nor the sale of a bot
  that may only sell (kill switch, suspension).
- **Older entries now known to be wrong.** H004's +6.1% was put down to the market ("luck in the market, not a
  bug", 12-04; the entry of 12-11 agrees): about 5 of those points were the counting fault of B038. Entry B001 of the
  bank said D07 was withdrawn: it ran in round 2 and failed its twins (p 0.126). Entry B002 credited the clean-room
  audits: the builder found it, before round 1.
- **Not repaired, and why:** `research/bank/2026-12-24-sweep.md` (what waits for his yes, and smaller weak spots).
  B034 stays open: it is a change to a scheduled task's prompt.
- **Checked.** Three independent reviewers. One recomputed the report's numbers (24 findings), one checked its bug
  register (45), and one tried to break the repaired code. The last one found three serious faults, all in the new
  price guard: a lost ex-date's dividend counted twice, a price from the middle of a day booked as its close, and a
  stored file nobody can read keeping every good download out. It also found more than a dozen small ones. All were
  repaired before the merge except two small ones, which are in the sweep file: up to 29 messages at once after two
  weeks with the Mac off, and a dividend that goes wrong when two faults meet. The reviewer found no gate, threshold,
  rule, fill or kill rule changed, and the same fingerprints. Full suite on the final code, in 102 parts: 5,092
  passed, 4 skipped, 2 expected failures (both open before this and still open), none failed.
- **Ledger.** Unchanged: 75 hypotheses, 251 trials, 8 lockbox looks. Nothing registered, no card run, nothing
  downloaded, nothing pushed.

## 2026-12-25: the stack bot refuses on an earlier missing price, speaks up, and is in the backup (B049 to B052)

- **Why.** The owner's "Yes to all five" of 2026-12-25 (the full review's list), this one first and live before
  2026-12-31, the bot's first full month-end. One change in what a bot does was allowed: this one may refuse to decide
  when prices are missing.
- **What changed.** `bank.yaml`, B049 to B052; `docs/STACK-BOT.md`, section 3; `docs/BACKUPS.md`;
  `research/drafts/stack-2/BOT-SPEC-DECISIONS.md`, item 8. In short: a decision is refused, with the fund and the day
  named, when a price its rules read on an earlier day is missing, or when more than 2% of the stocks lack a day; a
  missing or vanished price is said; "restated" is said from one cent up; the bot's records and both bots' stored inputs
  are in the nightly copy, and a day can be rebuilt in a new folder.
- **How often it would have refused.** None of its first four live decisions. Of 289 decision days in the 2017 to 2021
  research data: the 11 after 2021-10-25, a day on which 119 of 200 stocks have no stored bar.
- **Found on the way: January's new stocks.** The bot fetches a new stock's 15-minute bars from the month-end on only.
  On the half day of 2026-12-24, 167 of the 200 listed stocks traded under 40% of a usual day, and a day like that
  without 15-minute bars counts as no price. Six of the seven stocks January's list will probably add (EMR, EOG, KDP,
  KKR, MNST, MSI; not AXON) would lose that day. Before this change the bot would have decided without them and said
  nothing. Now it refuses that decision and every later one, because the day stays in the stretch for a year and each
  month's new stocks lack it. Fetching the bars changes what the decision reads, so it waits for the owner's yes on a
  branch of its own. D09 has the same gap, with a much smaller effect (the sweep file).
- **Checked.** An independent reviewer planted 55 faults (48 caught) and found nine points, no blocker: among them the
  one above, a volume of 0 that passed for a volume, a good copy that a damaged file would have pushed out after 14
  nights, one unreadable file that cost the whole night's copy, and a leftover SQLite journal that spoils a restored
  ledger. All were repaired or written down, and 40 faults planted in the repairs were all caught. The first count of
  those was wrong: 25 were "caught" by tests that failed in the throwaway copy even with nothing planted, because its
  temporary folder lay inside the copy. The run now has to pass unbroken first.
- **Checked again.** The same reviewer looked at the repairs: two full runs on whole made-up data (31 and 55 sessions)
  gave the decisions, books and lines of the code before the change. Four more points, all repaired: this log called the
  refusal one lost month-end; a link to the keys file would have been followed into the archive; a good copy still went
  after 14 nights when its file could not be read; one lost file was not said. Found with them: a main ledger that could
  not be read used to cost the whole night's copy, and the good copies of one that failed its check went after 14 nights.
- **And once more.** The bot's part was right as it stood; the backup had four rare cases left, each needing a fault that
  lasts two weeks, a second run on one day, or a disk with less room than one day's copy. All repaired: each place now
  keeps the newest 14 days and the newest 14 whole ones, a failed copy never takes the place of a whole one of the same
  day, and a file that cannot be read stays named by every day.
- **The last look** found two more in the backup. A folder that can be listed, but whose files cannot be looked at, cost
  the whole night's copy, the ledgers included; that was older than these repairs, which added the same for the folder of
  the copies. And the repairs themselves had opened three rare states in which the only good copy of a file that cannot
  be read could go. Repaired: whatever goes wrong with the files that never change, the ledgers are copied; nothing is
  removed from `kept/` on a night when one of them fails; and a restored day says what could not be copied that night.
  What is left is in the sweep file.
- **One more hole, merged later the same day (B054).** The reviewer of the waiting branch ran the New Year weekend with the
  Mac asleep. The bot makes a month's list in the month-end's run only (it can until 07:50 the next session), so January
  would have had none; N2 would have chosen from no stock on the first Friday, sold what it held and called it a
  decision. Such a decision is refused now, with the reason on the line. D09 is not affected: it makes up a missed
  evening. The reviewer then ran 55 evenings with and without the change: on whole data nothing differs. One more case
  is left, in the sweep file: N3 reads the list of three months before, so a list missed on 12-31 would matter to it on
  2027-03-31.
- **Ledger.** Unchanged: 75 hypotheses, 251 trials, 8 lockbox looks. Sealed fingerprint `8b8a12fbec213b0b`, unchanged.

## 2026-12-25: one daily message for all six bots, and a second price source that only raises a flag

- **Why.** Two more of the owner's "Yes to all five". Of the 19 evening notes since D09 started, 12 said that no bot
  had a position while D09 held 3 to 20 stocks, and none gave its result (B034). And every fund price in the lab came
  from one source.
- **The daily message** (`qlab brief`, `qlab/reports/brief.py`). One command reads the records of all six bots: a
  small table with the market beside it, what each bot did, and what went wrong. A warning is told once, by the time
  of the last message, and again only while it is still true. It says when the owner's own exit rule buys a put back
  early; that happened on 12-15 and 12-21 without a word. It only reads; with `--send` it is recorded in
  `reports/ops/notes.md` and sent, once a session. **Not switched on:** the check-ins write their notes by hand until
  the owner says yes to the sample of 2026-12-24.
- **The second price source** (`qlab/data/price_check.py`, `docs/BACKUPS.md`). After the nightly backup the 21 funds'
  stored prices of the last ten sessions are compared with Alpaca's, through the keys already stored. A price more
  than 0.25% apart, or a day or a dividend that only one of them has, is told once. No bot reads it and nothing is
  changed by it. From 2026-11-23 to 12-24: 966 opens and closes, the widest 0.05% apart, and all 25 dividends the
  same.
- **Cboe's VIX file** is no longer downloaded: no bot uses it and its licence is unclear. The stored file ends on
  2026-12-23.
- **Checked.** An independent reviewer recounted six sessions of every bot with their own code: every figure the same
  to one decimal but one, a coin-flip copy's on 12-24. (The table shows what the fund rules made, also on a day when
  an order window was missed.) They found one fault that would have made the message harmful, because sent late it
  said "Nothing needs you" whatever had happened, and 22 smaller ones in the two parts. All were repaired or written
  down. Then 73 faults were planted in the repaired code: 70 caught, and a test added for each of the other three. The
  reviewer looked at the repairs again: nothing in them can touch a bot, and the figures of the messages for all 23
  sessions were the same. One false alarm was left (a Mac asleep over two closes), and a decision of the stack bot
  that fails late was told to nobody. Those and seven smaller points are repaired too, and 33 more planted faults are
  all caught. A last look found nothing that had to change and seven small points: five are repaired, each with a
  test, and two are in the sweep file.
- **Ledger.** Unchanged: 75 hypotheses, 251 trials, 8 lockbox looks.

## 2026-12-25: how often the gates turn a real edge away (made-up prices; no trial, no gate changed)

The owner's yes: "Measuring missed edges. Write down the edge sizes and what counts as a good or bad result before you
run it. Report the result, but don't change any gate because of it." It is the planted-edge test that section 8 of
`docs/MASTER-PROMPT.md` asks for beside the noise test, and that was never built.

- **Order of things.** Plan with sizes and marks: a1a186f and 64b00e6 (what 0% means), before any code. Code, built
  and tried with 0% and 30% a year only: 4620de5. The first official run came after that (72e3ed5). An independent
  review, whose own simulation was written before it opened the lab's code, found that result too kind. The mistake
  was repaired (16db345) and the test run again under the same marks, as the plan asks. The figures below are the
  second run's.
- **The mistake.** The six earlier tries of the family were to be without an edge, but they were judged on the prices
  that hold it. A trade placed at random covers the middle of a quarter more often than its ends, so they held part of
  the edge too. That narrowed the family's spread and lowered G9's bar. The first result was 49.9% at 5% a year and
  94.4% at 10%.
- **Method.** Four kinds of made-up rule (4 to 50 trades a year) on a made-up fund, 1,000 markets each, with an edge
  of 2%, 5% or 10% a year after costs, put through the lab's own gate functions. No price file is read.
- **Result: mixed.** Share that gets through every gate before the lockbox, averaged over the four kinds: 0.3% without
  an edge, 5.7% at 2% a year, 43.3% at 5% (the line for good was 50%), 88.0% at 10% (the line was 80%). Gates v2 give
  43.6% at 5%. Of those that get through at 5%, 91% also pass the one look at the lockbox.
- **G9 asks for much more than the twin test does.** At 5% a year 98% beat their coin-flip twins but 44% pass G9, and
  in 37% of all cases G9 is the only gate that fails. It is not the gates alone: more years of data carry more through
  the same gates. Part of the reason is that the card's own good tries widen the spread G9 measures luck by. With them
  left out 78% would pass, and still 1% without an edge. (That look was added after the first run and is not in the
  plan.)
- **What the answer hangs on.** Not on fat tails or on calm and wild stretches, but on how well the made-up fund
  itself does, because G2 and G9 score all that a rule earns above cash: 8%, 21%, 43% and 67% get through at 5% a year
  when the fund earns 0%, 3%, 6% (used here) and 9% a year above cash. (Added after the review.)
- **Real life is harder than this.** The planted edges never fade.
- **Longer stock history would help a lot, and still not be enough** by the plan's lines: at 5% a year 2% get through
  with the five years the lab has, 43% with 24 years. Even at 10% a year only 7% get through on five years. The
  figures for 24 years assume a ruling the lab does not have: its stock G5 covers cards that start in 2016 or 2017, so
  today none would get through.
- **Found on the way:** the power check of loop v2 plants less edge than it says (the sweep list has it).
- **Nothing changes because of this.** G9's spread and the power check are questions for the owner after 4 January. No
  rejected card is reopened.

## 2026-12-25 (evening): the stock bots rank new months from today's S&P 500 members (W003, on the owner's yes)

- **Why.** D09 and Stack 2 choose from the 200 most traded members of the index, ranked anew each month. The member list
  they used ends on 2026-08-18. The same source has a newer one, to 2026-12-21: 11 stocks joined since and 11 left. The
  owner asked to see what it would change before a yes. With prices to 2026-12-24, four of January's 200: in BE, OKTA,
  LNG and RKT; out EMR, WM, AXON and EOG. D09 holds none of the eight and none of the 11 that left.
- **What changed.** The research's list is not touched, because its past results and the names of its stored files rest
  on it. The 22 changes are a small file of their own, `data/reference/sp500/live_changes.csv`, and
  `qlab/stockbot/members.py` puts them on top of the research's list. Five places in the two bots read that: the prices
  they fetch (D09 every evening, Stack 2 on a month's last one), the ranking, the panel, its plan of 15-minute bars and the
  years of history a new stock lacks. December's list and every older one stay as they were made.
- **Strict on purpose.** A missing or empty file, a row that does not fit, or a change the research's list already has
  stops both bots with a reason, on any day: D09 then neither buys nor sells, and neither bot books the day
  (`OPERATIONS.md` says what to do). So no month is ranked from the old members because a file went missing. Rows lost at
  the end of the file are not noticed by the bots; the tests hold the file against the source.
- **Not a rule change.** The universe is still "the 200 most traded members", with today's members. It is a change to
  what the bots can buy all the same, so it waited for the owner's yes. Two things follow at once. Stack 2 holds one
  of the four that drop out, WM (0.2% of its book). And its sleeve N3 counts a stock that was not on the list three
  months earlier as rank 201, so BE, LNG and OKTA look like stocks whose trading jumped: it goes short on them at
  three month-ends only because they joined the index. RKT, near the end of the list, is at the edge of the same
  group. That is the card's own rule, unchanged.
- **Checked.** From the source's copy the tool gives the stored file again, byte for byte, and on 2027-01-04 the bots'
  members are the source's own 503. No session up to 2026-12-30 changes. A practice run took both bots' real code from
  2026-12-28 into January on copies of their files, once with the new list and once with the old one. Prices after
  12-24, and all of the new stocks', were made up; nothing was downloaded. Both bots made the same January list, kept
  December's as it was, and held the same stocks until January's list took over. Stack 2's nine sleeves decided on the
  month-end, and D09's nightly checks matched every day. The change needs B053 beside it: without that Stack 2 refuses
  the month-end, with either list (tried). All 58 faults planted in the final code are caught by its 60 tests. Four
  got through at first, two of them the reviewer's, and have a test now.
- **Reviewed.** An independent reviewer derived the 22 rows again from the source and held them against S&P's
  announcements, and ran both bots further on copies, with made-up prices: D09 to 2027-01-15, Stack 2 to 2027-03-02,
  asleep over the month-end, run twice, and with a damaged file. The lists came out right each time. What they found
  is repaired: D09 would have made January's list without a new stock whose first download failed, for the whole month
  and without a word (it now waits and tries again, and a WARNING names a stock the list was made without); a file
  without rows was taken as "no changes"; two tests would have failed at the next update; and three pages said too
  little.
- **Reviewed again (2026-12-26).** The second look found that the new waiting had no end: with one stock failing for
  days D09 would have had no list and bought nothing. It now ends at 07:50 New York before the month's first session,
  as the stack bot's own wait does, and the list is made without the stock. A long wait also brought out an older
  fault (B055): a try that comes after a later evening's cut the newest days off the daily files, and the next
  decision would have bought nothing without a word. It never happened. A try now asks for the rows up to the newest
  stored day. D09's whole bot was run through both on copies. One new stock failing for a week: the list was made at
  07:52 on Monday without it, and the bot bought that day. The new stocks' history failing until Tuesday night: no
  buying on Monday and Tuesday, with a WARNING each day, and from Wednesday on every decision matched its replay. A
  third look, at these repairs, found nothing that had to change; an older case it came across is on the sweep list (a
  list made only after the next evening's download).
- **For the evening of 2026-12-31.** The Mac should be awake until about 14:30 Pacific. The stack bot has no January
  list if it sleeps until 04:50 Pacific on Monday 2027-01-04, and D09 buys nothing that Monday if it sleeps until
  after the open: the years of bars of BE, LNG, OKTA and RKT can only be downloaded while the market is closed.
- **Ledger.** Unchanged: 75 hypotheses, 251 trials, 8 lockbox looks. Both bots' sealed fingerprints are unchanged.

## 2026-12-26: the owner's yes to the daily message, January's new stocks and the newer member list

- **The yes.** "Yes to all three. The sample looks good. Do the practice run with the new stocks' real prices first,
  and if anything looks wrong, leave the new list out and put the other two live. Have it live by Wednesday 30
  December, then push once." With it B034, B053 and W003 go live together.
- **Practice with real prices (W003).** What would count as right was written down before the month-end was reached.
  The eleven new stocks' prices were fetched through the bots' own feed into a scratch folder, outside the lab's
  files: daily rows from 2016, and the 15-minute bars of 2026 to 12-24. All eleven are whole: every session, every
  regular bar, no blank, and each day's last bar within 0.8% of its close. Then both bots' real code ran into January
  on copies of their files, Stack 2 to 01-08 and D09 to 01-06; prices after 12-24 were made up. Both made the same
  January list: BE, LNG, OKTA and RKT in, the four lowest-ranked out, December's as it was. Stack 2 decided on 12-31
  and on Friday 01-08 with a price for each of its 200 stocks on every day, and its positions in the four are of the
  usual size (at most 0.63% of the book; the largest today is 0.89%). D09 finished every step at the first try, every
  nightly check matched, and it held the same stocks on all seven days as in a run with the old list.
- **Seen on the way.** Two of the eleven had a jump to explain. RKT's 71% is a real day, 2021-03-02. SN's ticker
  belonged to another company until SharkNinja was listed on 2023-07-31: its daily file holds that company's prices
  and then a flat line without trades. No live rule reads that far back (252 sessions at most), and SN is not among
  the 200. The sweep list has it for the research.
- **The daily message** goes out from Monday 2026-12-28. The two weekday check-ins run `qlab brief --send` and pass on
  what it printed (`prompts/`).
- **Ledger.** Unchanged: 75 hypotheses, 251 trials, 8 lockbox looks. Both bots' sealed fingerprints are unchanged.

## 2026-12-26: weekly sprint (scheduled, unattended); no card run; two ideas refused by the power check

- **Preflight.** Started 10:01 Pacific. Market closed, tree clean, last write-up 2026-12-19 (seven days), no
  `var/SPRINT_RUNNING`; it was written at the start and removed at the end. Not the first Saturday: no monthly review.
- **Checks.** Data refresh: every series usable except T10Y3M (known). Bank check passed.
- **Live week.** Critic `research/reviews/review-2026-12-26.md`: nothing outside its range, no flag, no checkpoint near.
  H004 +1.02%, H007 -0.07% (23 sessions); D09 +1.00% vs control +3.49% (19 sessions, 48th percentile, live twins p
  0.95); O01 lead -0.24% (2 cycles), O02 -0.40% (13); stack bot -0.10% vs -0.04% (7 sessions). PRE_OPEN and PRE_CLOSE of
  12-23 were missed (B040).
- **D09's incident of 12-23 (check:mismatch), a false alarm, filed under B040.** The decision failed closed because XLB's
  file lacked 12-22. The live book kept CDNS and SNPS, bought on 12-22; the exact replay read the same files, could not
  rebuild 12-22's picks and lacked both. The checks of 12-22 and 12-24 matched with both held. That the lost row is the
  cause is inferred from these records; the damaged files themselves were not replayed again.
- **Bank.** W001 to W004 at 19 sessions; W005 at 14: 137 fill checks, 119 pass, 9 fail, 9 unchecked (this week 35, 2, 5).
- **Reading.** `research/papers/2026-12-26-followed-families-new-evidence.md` and
  `2026-12-26-forced-selling-in-closed-and-leveraged-funds.md`. No candidate near 5% a year after publication and costs,
  long-only. Closed-end fund discounts are the one open lead (18.2% a year long-short, gross, to 2011; needs asset
  values the lab does not have).
- **Power checks (200 sims, seed 0, made-up prices only).** Drafts in `research/drafts/slate-6/` (labels H045 and H046 are
  draft labels), classes in `qlab/strategies/slate6.py`, tests in `tests/test_slate6_drafts.py`:
  - All-month rebalancing on a drift band (rebalancing_flows), edge 5%/yr, a ceiling: p_all 0.035 (G2 0.93, G3 0.295, G9
    0.035). Refused, entry 5.
  - SPY after a falling last week of the month (month_payment_cycle), edge 3%/yr, in sample and gross: p_all 0.21 (G2
    0.86, G3 0.295, G9 0.325). Refused, entry 4.
  Memory checked: H003, H004, H007, H009, H019, H029, H031, H032, H035.
- **Memory search repaired** (`qlab/research/memory.py`): hyphens and underscores count as spaces, so "lead lag" finds
  H030. An empty search before today did not prove that an idea was new.
- **Ledger.** Unchanged: 75 hypotheses, 254 trial rows (251 counted), 8 lockbox looks. Cards this week: 0 of 6. Nothing
  live changed, nothing promoted, nothing pushed.
- **Tests.** All 5,560 collected tests were run in parts on the final code: 5,552 pass, 7 skipped, 1 expected failure. One test (`test_i1_i2_the_lock_busy...` in `tests/test_stackbot_build.py`) first failed because of how the suite was split: the test names on the command line contained the words `qlab.cli stackbot tick`, which its process check looks for. Run as a whole file, all 105 tests there pass. No code was changed for it.
