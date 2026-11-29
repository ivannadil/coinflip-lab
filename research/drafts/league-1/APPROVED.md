# League 1: the owner's approval

Paper trading only. Written 2026-11-29, before any draft in this folder was run on real prices.

## The question and the answer

The morning report of 2026-11-29 asked for a yes on three rule changes before the contest could run, and the
closing question was: "Run round 1 of the contest under the three rule changes in the report?"

The owner's answer, 2026-11-29 at about 08:30 Pacific, verbatim:

> yes, run the rounds.

## What the yes covers

As written in the morning report (`reports/overnight/2026-11-29.md`) and `docs/INTRADAY-LEAGUE.md`:

1. **16 ideas in one week**, for this slate only. The lab's limit of six new hypotheses a week is replaced, for
   this slate, by the test for luck across the whole field.
2. **A history rule for intraday ideas** in place of gate G1's ten years: at least 300 trades, with the
   three-stretch design below.
3. **Three stretches of history**: round 1 is 2016-01-04 to 2019-12-31 (all 16 drafts and their neighbours),
   round 2 is 2020 to 2021 (finalists only, rules frozen), and 2022 onward is kept for the final.

"The rounds" is read as rounds 1 and 2. The final is the one look at 2022 onward. It is opened only for what
survives round 2, only after the clean-room audit the lab requires before any lockbox, and the owner is told
before it is opened.

Not covered: the arena and any new background job; any push to GitHub; any new download. Ideas added after this
slate (the owner asked the same morning for more, starting with "buy the rumor, sell the news" before CPI and
payrolls) are a separate slate with its own count. They do not join league 1's field.

## Settled before the run

The documents left a few choices open. Each is fixed here, before any result exists.

- **Finalists are judged on each draft's baseline.** Neighbours are run the same way, recorded as trials, put in
  the field-wide test, and reported to show whether a result depends on the exact setting. A neighbour does not
  go through on its own.
- **Round 1 finalist:** passes the look-ahead test, made money after measured costs, still made money at double
  cost, and beat its coin-flip twins (p at most 0.05), on the scored sessions 2016-04-01 to 2019-12-31.
- **The field-wide luck test** covers all 47 runs on the scored sessions of the round. The deciding number is
  Hansen's SPA test (consistent p-value) at most 0.05; White's Reality Check is reported beside it, and so is the
  same test on the 16 baselines alone. The SPA test is the one that is not weakened by the many rules expected to
  lose money after costs.
- **Round 2** (finalists' baselines only, settings frozen; the 120 sessions before 2020 are history, not scored):
  a finalist holds up if it passes the look-ahead test, made money after costs, and beat its coin-flip twins
  (p at most 0.05) on 2020 to 2021. The result at double cost is reported.
- **History rule:** at least 300 trades over the scored sessions of rounds 1 and 2 together, checked after round 2.
- **Champion:** named only if the SPA test passes in round 1 and at least one finalist holds up in round 2 and
  meets the history rule. If two or more do, their equal-weight team is also scored on round 2, as one more
  recorded trial.
- **Twins:** 500 a run, seed 3. A custom twin (L06, L09, L10, L14, L15) is drawn by the rule's own null on the
  whole panel of the round, so the rule keeps its history, and then cut to the scored sessions. L15's twin moves
  each trade to an ordinary session of the same year, so in 2016 a twin trade can land in the unscored first
  sessions and drop out; L15 has too few trades to meet the history rule in any case.
- **Look-ahead test:** the conventions' defaults (`qlab/intraday/leak.py`), on the whole panel of the round,
  history sessions included.
- **Costs:** `IntradayCostModel.measured()` from `data/reference/half_spread_bps.json`, and the same doubled.
- **Field-wide bootstrap:** 2,000 draws, seed 17.
- **Noise test:** the calibration of 2026-11-29 (`research/reports/calibration/intraday-noise-2026-11-29.json`,
  random rules on real SPY minutes) is the fresh noise test for these rules. The history rule only makes passing
  harder.
- **Every run is a trial** in the ledger (`kind` `league1_r1_baseline`, `league1_r1_neighbour`,
  `league1_r2_baseline`), with the hash of its draft, the code commit and a fingerprint of the minute files read.
