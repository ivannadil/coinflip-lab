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
