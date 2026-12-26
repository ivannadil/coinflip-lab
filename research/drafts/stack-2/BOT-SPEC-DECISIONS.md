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
8. **Prices that are not there (2026-12-25, the owner's yes).** The full review of 2026-12-24 found that the bot looked
   for its signal funds on the decision day only, said "restated" for changes far below a cent, and was in no backup.
   The owner's words: "Let the stack bot refuse to decide when an earlier day's price is missing, speak up when a price
   disappears, and stop saying "restated" over less than a cent", with "No changes to gates, thresholds or what any bot
   buys or sells, except that the stack bot may refuse to decide when prices are missing". So:
   - **Refuse.** 7.5 (e) also covers the days before the decision day that the day's rules read: the closes of the 15
     signal funds over 252 sessions for the monthly sleeves; SPY over the same stretch, the nine sector funds at the
     week-end before and their volumes over 26 weeks for N2. A volume missing on an earlier day, or of 0 on any day
     (which is how Yahoo's data say they have none), fails N2 only, at once. More than 2% of the stocks without a bar on an earlier session of the
     stretch counts as missing too, the limit 7.5 (b) sets for the day itself: of that session's list, or of the next
     session's, which the decision chooses from. A missing price waits as the day's own inputs do. The day's sleeves
     decide together, so a price that one of them reads stops them all; one that none of them reads stops nothing. A day
     that the vendor never repairs therefore stops every decision for 252 sessions, unless the owner accepts it.
   - **The month's list** (7.5 (g)) is asked for on a week-end too. It is ranked from prices on the month-end only; if no
     run could make it then, N2 would choose from no stock at all, which means selling everything it holds. The owner
     allowed refusals "when prices are missing"; a missing list is read here as prices that were never fetched.
   - **Speak up.** A WARNING on the line until the price is back; for a single stock's bar, on one evening. Item 6's "No
     Discord alert" stands.
   - **"restated"** (13.1) is said from $0.01 on a book's equity. The ledger still keeps every restatement above 1e-9,
     and one that cannot be explained is an ERROR whatever its size.
   - **Backups** (item 6): done, `docs/BACKUPS.md`.
9. **The members a new month is ranked from (2026-12-26, the owner's yes).** The card and N13 name it as a limit that
   the member list ends 2026-08-18, so stocks added to the index since could not enter. From January 2027's list on
   the bot ranks D09's live members: the same list with the changes since then (`qlab/stockbot/members.py`). Nothing
   else about the universe changes: the 200 most traded members, ranked once a month. One consequence of the card's
   own words: N3 counts a stock that was not on the list three months before the new one as rank 201, so stocks that
   join the index look like stocks whose trading jumped. BE, LNG and OKTA go into its short leg for that reason alone
   on 2026-12-31, 2027-01-29 and 2027-02-26, and RKT may: it is near the end of the list, at the edge of that group.
