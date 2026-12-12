# The stack bot: the lead's decisions on BOT-SPEC.md's open items (2026-12-12, before any bot code)

These settle the open items of section 21 of `BOT-SPEC.md`. Where this page and BOT-SPEC.md differ, this page wins,
and the card wins over both.

1. **15-minute bars.** Yes. They come from the same Alpaca market-data feed and fence that D09 already uses daily, so
   they are not a new source or a new kind of download (the card's criterion (f)). The bot keeps its own copy, about
   five requests a day.
2. **Funds follow the card (R1 and "The shadow bot"):**
   - SPY, IEF, HYG, GLD and the nine sector SPDRs come from the stored files `data/cache/daily/<SYMBOL>.csv.gz`.
     These are Yahoo's, refreshed daily by the fund tick, and the bot reads them only.
   - Only USO and UUP come from Alpaca's daily bars.
   - The vendor self-check compares USO and UUP (Alpaca against the stored Yahoo files) on the days they overlap.
   - If a fund input for the day is missing at run time, the phase retries on later ticks until a cutoff (choose it
     in the spec, before 17:00 New York). Past the cutoff it is an ERROR with no decision that day (item 6).
3. **The live control** draws once for each spell, at the spell's start.
   - The draw uses the card's fallback eligibility: the choice set at the start decision, and the key must not be
     held by the control's same sleeve at decisions i0-1 or i0.
   - It holds the key until the real spell ends.
   - This is the live control's only difference from G3's twin, because live spell lengths are not known in advance.
     Write it down as such.
4. **Contract additions** A1, A2 and (optional) A4 went to builder A, and A3 to builder B, on 2026-12-12.
5. **D09's possible year-boundary fault** (section 21, item 5) is outside this build. Nothing here touches D09. The
   lead raises it with the owner separately.
6. **Smaller calls, confirmed:**
   - **A missed decision** carries the previous one, with no trades, as D09 does.
   - **Kill levels** flag a review and never suspend.
   - **"Trails for twelve months"** means behind the control at 12 consecutive month-ends.
   - **No Discord alert** from the hook on failure: failures show on the line and in `stackbot status`.
   - **Backups.** Adding the stack bot's database to the nightly backup needs the owner's yes. It is not in this
     build, and he will be asked later. The spec must say how the books are rebuilt from the stored daily inputs if
     the database is lost.
7. **Merge.**
   - The research modules (data, the stack, the engine, twins, the runner, the noise test) may merge into the live
     folder as soon as they are reviewed. They do not touch the tick.
   - The bot (the tick hook and `qlab/stackbot`) merges only on Monday 2026-12-14 after 14:30 Pacific (after D09's
     first paper CHECK), or on Tuesday 2026-12-15 between 06:45 and 12:00 Pacific. Either way, only when no bot lock
     is held and no tick is running.
