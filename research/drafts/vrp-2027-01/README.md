# Options research, overnight 2026-12-18 to 19: selling options for the premium (drafts for January)

PAPER research only, on the owner's pasted request of 2026-12-18 (night). Its limits, quoted: "Save for my yes in the
morning (write them down, don't do them): any push, purchase or download, sign-up or key, lockbox look, gate or
threshold change, registering or running a counted trial, and any change to the running bots, their configs, the
tick, launchd or the scheduled tasks." And: "committed only on its own branch. Merge nothing into the live folder
tonight."

**Nothing here is registered, nothing ran as a trial, nothing from 2022 on was read, and the live folder was not
changed.** The branch is `vrp-research`.

The owner's read-through is `~/Desktop/Claude/coinflip-lab/options/2026-12-19-selling-options-overnight.md`. This file
is the record: what was done, where the numbers come from, and what waits for him.

## What was done

1. **The literature.** The lab's notes of 12-04 and 12-11 already covered SPY put-writing, costs and the tail. A
   scout filled the gaps (other underlyings, the call side, VIX futures, expiry, strike, timing, early assignment,
   data sources) in `research/papers/2026-12-19-option-premium-underlyings-calls-vix-futures.md`. It read web pages
   only; four links turned out to be PDFs, which the fetch tool saved automatically, unread and unused, outside the lab.
2. **The lab's own numbers**, read only:
   - O01 and O02 from `var/optionsbot/state.db` (opened read-only): O01, 1 cycle, lead -0.28%; O02, 9 cycles, -0.29%
     in all (t -0.3). Median cost 0.0094% and 0.0045% of the book a cycle. Nothing was tuned on them.
   - H040 from `research/reports/H040/prelock.md` (rejected 12-11).
   - The modelled put series before 2022: `analysis/describe_putmodel.py` and its output.
3. **The noise of a sold put against a daily delta control**, which sets how long any put card needs:
   `analysis/hedge_noise.py` (SPY on the lab's model) and `analysis/hedge_noise_assets.py` (other funds, with a
   stand-in for implied volatility). Both read the cache to 2021 only and write nothing. Monthly 2.15% a year, weekly
   3.32%, one session 6.22%; within 10 years at 2.4% a year: monthly 76%, weekly 29%, one session about 1%.
4. **Three drafts** (`J1`, `J2`, `J3` below), none registered.
5. **The pullback reel check** added to `RESEARCH_LOG.md` (on this branch), re-run and matched.

## The drafts

| Draft | What | Power | Status |
|---|---|---|---|
| `J1-half-size-short-vix-futures-in-contango.md` | Half-size short of 1-month VIX futures, only when the front future is above the VIX | Not computable tonight (no data); on published numbers near the 50% line (G9's bar 0.80 over 16 years against an always-short Sharpe of about 0.4) | Draft for January; needs data |
| `J2-vix-high-put-write-model.md` | The modelled monthly put, only when VIX is above its one-year median | **The tool: p_all 0.13** at the published 0.9% a year (58% at 3%); G1 fails on made-up prices | **Refused**: `research/memory/not-judgeable.yaml` entry 1 (this branch) |
| `J3-monthly-tlt-put-forward.md` | A monthly TLT put against its delta control, forward like O01 | The lab's arithmetic (the tool knows no options cards): about 63% within 10 years if the hedged put earns half the published Treasury Sharpe; 32% at three-eighths | Draft for January; needs a bot build (or a data purchase and a backtester) |

The family `volatility_risk_premium` takes at most two new cards a calendar month, so J1 and J3 are the two January
candidates. Each runs only after its power check passes and the owner says yes.

## Code on this branch (for the power check only)

`qlab/strategies/vrp_drafts.py` holds J2's rule (`vix_high_put_write`), imported from the end of
`qlab/strategies/slate4.py`. It is not wired to any bot and has no tests of its own. The 529 tests of the strategy
modules (`test_slate2_build`, `test_slate3_build`, `test_slate4_build`, `test_slate4_spec`, `test_h044_build`) pass;
the full suite was not run tonight.

## Waits for the owner

1. Merging this branch into the live folder (with the bot locks, after the sprint, outside 12:20-14:00 on a trading
   day, after a full test run).
2. J1's data: Cboe's VIX futures history (licence question), or SVXY and VIX3M.
3. J3's path: TLT in the options bot (a build and a watched session), or option history (a purchase) and an options
   backtester.
4. Registering J1 or J3 in January, each a counted trial, after a passing power check.
5. Whether the lab's existing VIX file, from Cboe's site, needs a licence (not legal advice).
6. Any push.
