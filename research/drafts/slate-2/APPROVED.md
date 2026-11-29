# Slate 2: the owner's approval

Paper trading only. Written 2026-11-29, before any slate-2 rule was run on real prices.

## The question and the answer

The closing question of the late-morning report was: "Run slate 2's nine new ideas now, past the six-a-week
limit?" The owner's answer, 2026-11-29 at about 10:45 Pacific, verbatim:

> Yes, run all nine

and, a minute later, while the cards were being registered:

> Be careful for bugs, if none of them still work, turn up the creativity a notch

## What the yes covers

- **Nine new ideas this week, past the lab's limit of six:** 27 runs, 21 on the daily engine and 6 on the
  intraday engine.
- **The seven daily drafts** are registered as hypothesis cards with only their id and status changed: S01 as
  H021, S02 as H023, S03 as H024, S04 as H025, S05 as H026, S06 as H027, S08 as H028. They run through the daily
  pipeline (`qlab research run`) in one call, so the batch false-discovery check (G10) covers all seven. The gates
  are unchanged. A card that passes every pre-lockbox gate gets the lab's usual clean-room audit and then its one
  lockbox look, as in batch 1. Promotion to shadow still needs its own yes.
- **The two intraday drafts, S07 and S09,** run as league 2 under league 1's design and the intraday history rule
  and stretches approved that morning: round 1 is 2016-04-01 to 2019-12-31 (6 runs), round 2 is 2020 to 2021 for
  finalists, and the final (2022 onward) is opened only after an audit and after telling the owner. Same four
  conditions, same twins (500 a run, seed 3), same measured costs and double costs, same look-ahead test. They run
  under intraday conventions 1.5.
- **League 2's luck test** is its own six runs (Hansen's SPA, consistent p at most 0.05), because league 1's
  approval called later ideas "a separate slate with its own count". The same test over all 53 intraday round-1
  runs of leagues 1 and 2 is reported beside it.

Not covered: promotion of anything; the arena or any background job; any push to GitHub; any download.

## Settled before the run

- The twins of the five-session neighbours of H025 and H028 could place only about half their trades. The runner
  computes no twins for neighbours, so nothing changes (`RECONCILIATION.md`).
- Descriptive numbers the drafts ask for (H021 by quarterly and other months; H024's share of sessions inside H007's
  windows; H026's share of picks equal to the top three by 252-session return) are computed after the run from the
  same rules and data. They are not new trials and decide nothing.
- Before the run, a signal-only check counts each rule's trades on real prices without computing any return, to
  catch a calendar or data bug (the owner asked for care with bugs). It decides nothing and changes no setting.
- "If none of them still work, turn up the creativity a notch": a third slate is drafted only if none of the nine
  passes, from a new brief committed before its drafts, with every run counted.
