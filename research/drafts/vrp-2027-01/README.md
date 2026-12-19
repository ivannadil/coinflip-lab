# Options research, overnight 2026-12-18 to 19: selling options for the premium (drafts, none registered)

PAPER research only, on the owner's pasted request of 2026-12-18 (night). Its limits, quoted: "Save for my yes in the
morning (write them down, don't do them): any push, purchase or download, sign-up or key, lockbox look, gate or
threshold change, registering or running a counted trial, and any change to the running bots, their configs, the
tick, launchd or the scheduled tasks." And: "committed only on its own branch. Merge nothing into the live folder
tonight."

**Nothing here is registered, nothing ran as a trial, and the live folder was not changed that night.** No lab market
data from 2022 on was read (every script cuts at 2022-01-01). What was read from after 2021: the options bots' own
December 2026 cycles (read-only) and published figures in the literature (for example SVXY's 10-year record to November
2026).

**Merged into main on 2026-12-19, after the weekly sprint, on the owner's "Yes, merge it"** (item 1 of "Waits for the
owner" below). The merge registered nothing and ran no trial.

The owner's read-through is `~/Desktop/Claude/coinflip-lab/options/2026-12-19-selling-options-overnight.md`. This file
is the record: what was done, where the numbers come from, and what waits for him.

## What was done

1. **The literature.** The 12-04 and 12-11 notes already covered SPY put-writing, costs and the tail. A scout filled
   the gaps in `research/papers/2026-12-19-option-premium-underlyings-calls-vix-futures.md`: other underlyings, the
   call side, VIX futures, expiry, strike, timing, early assignment and data sources. It read web pages only; four links
   turned out to be PDFs, which the fetch tool saved automatically, unread and unused, outside the lab.
2. **The lab's own numbers**, read only:
   - O01 and O02 from `var/optionsbot/state.db`, opened read-only: O01 1 cycle, lead -0.28%; O02 9 cycles, -0.29% in
     all (t -0.3). Cost a cycle: O01 0.0094% of the book (one cycle); O02 mean 0.0060%, median 0.0045% (about 1.5% a
     year). Nothing was tuned on them.
   - H040 from `research/reports/H040/prelock.md` (rejected 12-11).
   - The modelled put series before 2022: `analysis/describe_putmodel.py` and its output.
3. **The noise of a sold put against a control re-set to its delta every session**, which sets how long any put card
   needs to prove anything: `analysis/hedge_noise.py` (SPY on the lab's model) and `analysis/hedge_noise_assets.py`
   (other funds, with the fund's own past volatility x 1.10 standing in for implied volatility). Both read the cache
   to 2021 only and write nothing. Noise a year: monthly 2.15%, weekly 3.32%, one session 6.22%. At PUT's long-run alpha
   (2.4% a year, 1986-2018, before costs; Bondarenko, a measure against a fixed market mix, not this daily control),
   looked at once in year ten: monthly 76%, weekly (t 2.84) 29%, one session (O02's t 3.64) about 1%.
4. **Three drafts** (below), none registered.
5. **The pullback reel check** added to `RESEARCH_LOG.md` (on the branch, now merged), re-run and matched.
6. **An independent review** of the report, this record and the drafts against their sources. It found no breach of
   the limits and a set of errors, all corrected before the final commit: J2's trade count (G1 counts runs), J1's odds,
   the yearly costs, the source of the 2.4%, J3's registration and its assumption, and plain-language wording.

## The drafts

| Draft | What | Power | Status |
|---|---|---|---|
| `J1-half-size-short-vix-futures-in-contango.md` | Half-size short of 1-month VIX futures, only while the front future is above the VIX | Not computable (no data). On published numbers far below 50%: G9's bar 0.80 over 16 years (higher for crash-tailed returns) against published Sharpe ratios of 0.36 to 0.4 | Not recommended; the data question is listed only in case the owner wants the check run |
| `J2-vix-high-put-write-model.md` | The modelled monthly put, only when VIX is above its one-year median | **The tool: p_all 0.11** at the published 0.7% a year; **G1 fails on the real VIX at any edge** (48 runs in 29 years, under 60) | **Refused**: `research/memory/not-judgeable.yaml` entry 3 (on committed code; entries 1 and 2 are the 12-19 sprint's) |
| `J3-monthly-tlt-put-forward.md` | A monthly TLT put against its delta control, forward like O01 | The lab's arithmetic (the tool knows no options cards): about 63% by year ten if the hedged put earns half the published Treasury Sharpe; 32% at three-eighths | Cannot be registered as written: loop v2 asks for `qlab power` at 50% or more, which cannot check options cards. Needs the owner's exception or a power check for options cards, then a bot build and a watched session |

The family `volatility_risk_premium` takes at most two new cards a calendar month.

## Code (for the power check only)

`qlab/strategies/vrp_drafts.py` holds J2's rule (`vix_high_put_write`), imported from the end of
`qlab/strategies/slate4.py`. It is not wired to any bot and has no tests of its own. The strategy-module tests
(`test_slate2_build`, `test_slate3_build`, `test_slate4_build`, `test_slate4_spec`, `test_h044_build`: 529 tests with
their parameter cases) pass; the log is `analysis/strategy-tests.txt`. The full suite was not run that night; it
ran twice before the merge (item 1 below).

## Waits for the owner

1. **Done, 2026-12-19.** Merging this branch into the live folder, on the owner's "Yes, merge it" (about 08:09
   Pacific). The full suite on the branch as written that night (ad9647f): 5,020 passed, 4 skipped, 5 expected
   failures (54 min). The weekly sprint then committed de2fa64, which changed three of the same files, so the branch
   was rebased onto it: `RESEARCH_LOG.md` keeps both entries in date order, the register keeps the sprint's two
   refusals as entries 1 and 2 and J2's as entry 3, and `slate4.py` imports `slate5`, then `vrp_drafts`. The original
   commits stay on the local branch `vrp-research-overnight`; J2's power check ran on 7307014 there, which is 3d8faf6
   after the rebase. The full suite on the rebased code (b93be73): 5,027 passed, 4 skipped, 7 expected failures
   (63 min). Merged with this note as a fast-forward, with the bots' locks held. Not pushed.
2. J3: an exception to the power-check rule for options cards, or a power check for them; then TLT in the options bot
   and a watched session. Or option history (a purchase) and an options backtester.
3. J1, only if wanted: VIX futures history from Cboe (free files seen from 2013 only; licence question).
4. Registering anything in January, each a counted trial.
5. Whether the lab's existing VIX file, from Cboe's site, needs a licence (not legal advice).
6. Any push.
