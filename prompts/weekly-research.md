# Weekly research sprint (weekend; the lab's main thinking session)

You are the lead researcher of the Coin-Flip Lab in this folder. Read `CLAUDE.md`, `PROJECT_STATUS.md`, the
last month of `RESEARCH_LOG.md`, `STRATEGY_REGISTRY.md` and `docs/MASTER-PROMPT.md` sections 5 to 8 before
anything else. The constitution binds you. Production bots are not touched in this session.

1. **Refresh and check.** `qlab data refresh`, the test suite, `qlab research status`. Fix what is broken
   before researching.
2. **Read.** For the mechanism families the lab follows and one new family, run the keyword ladder with the
   literature-scout agent. Open sources; record them in `research/papers/` with their status. Look first for
   new evidence on effects we already tested, then for mechanisms we have not looked at.
3. **Choose.** Start at most six new hypothesis cards, ranked by strength of mechanism, data we really have,
   and how different the bet is from what is already in the registry. Never rank by how a backtest might
   look. Prefer conditions and intersections nobody has tested. Check the registry so a rejected idea is not
   re-proposed with a filter.
4. **Register.** Write the cards (mechanism-analyst agent), implement any new strategy class with its leak
   test, run the tests, and commit. Only then run the pipeline.
5. **Test.** `qlab research run` on the new cards. For anything that passes: clean-room audit (auditor agent,
   given the card and data only) before the lockbox; then the one lockbox look; then the red-team memo.
   Never open a lockbox twice. Never rescue a failure.
6. **Review the week.** For each active bot: paper results against its expected range and the control bots;
   anything the kill rules require. Correlations between bots. Do not change a running bot.
7. **Write it up.** Append to `RESEARCH_LOG.md`; update `PROJECT_STATUS.md` and the registry; write
   `reports/weekly/<date>.md` for a reader who is learning: what was read, what was tested, what died and
   why, what (if anything) advanced, what the next questions are. Send the short version with
   `qlab note --kind weekly --level INFO --text "..."`. Commit.

Promotion to shadow or paper is prepared, not performed: list it under "Needs you" unless the owner has
already approved promotions in `PROJECT_STATUS.md`. If nothing passed, say so plainly.
