# Operations runbook

Everything here is **paper trading**: simulated orders in a local book, no real money, no live brokerage.
Run commands from `~/coinflip-lab`. `Q` below stands for `.venv/bin/python -m qlab.cli`.

## What runs, and when

| Layer | What | How it is started | Needs |
|---|---|---|---|
| The tick | Deterministic Python, no AI. Decides from New York time and the exchange calendar which phase is due. | launchd job every 2 minutes, at app priority (`ops/install.sh --yes`) | Mac awake, you logged in |
| Daily Claude check-ins | Morning check and evening review (`prompts/`). They look and report; they never trade or edit. | Two scheduled tasks in the Claude desktop app | Mac awake; the Claude app open |
| Weekly research sprint | `prompts/weekly-research.md`: reviews the live week, reads, registers and tests up to six new ideas, writes the week up. Never touches the live side. | A scheduled task in the Claude desktop app, Saturdays about 10:00 Pacific | Mac awake; the Claude app open |
| Monthly review | `prompts/monthly-review.md` | **not scheduled**; run by hand or schedule later | your yes |
| You | Accounts, keys, approvals, anything about real money | by hand | |

**Switched on 2026-11-21, on the owner's yes:** the tick (launchd job `com.coinfliplab.tick`), the two daily
check-ins (`coinflip-morning-check`, weekdays about 05:45 Pacific; `coinflip-evening-review`, weekdays about
13:25 Pacific) and, on a second yes the same evening, the weekly research sprint (`coinflip-weekly-research`,
Saturdays about 10:00 Pacific). `Q status` shows `scheduler: launchd job installed and loaded`. Installing or
changing any scheduled job still needs the owner's explicit yes each time.

Tick phases (New York time; the calendar's real close is used, so 13:00 on early-close days):

| Phase | Window | Work |
|---|---|---|
| Pre-open | 60 to 12 min before the open | refresh data, check the last bar is the previous session, compute today's positions, queue opening-auction orders |
| Post-open | 5+ min after the open | record opening fills |
| Pre-close | 40 to 15 min before the close | compute tonight's positions, queue closing-auction orders |
| Post-close | 10+ min after the close | record closing fills, mark to market, parity check, daily report, digest; until 50 min after the close, ask again for funds the other bots wait for |

In Pacific time on a normal day: pre-open 05:30 to 06:18, post-open from 06:35, pre-close 12:20 to 12:45,
post-close from 13:10. A window that passes while the Mac is asleep is **skipped and logged, never chased**.

Behaviour worth knowing:
- A run reads the clock after start-up and again before each decision. On 2026-11-23 a run launched at
  15:11 New York took 13 minutes to get going, still believed it was 15:11, and did nothing; launchd started
  no other run before 15:50, so the closing window passed with the Mac awake. The job then ran as
  `ProcessType Background`, which lets macOS throttle it on a busy Mac. Since that evening it is `Interactive`
  (the priority an app gets) and starts every 2 minutes, about twelve chances inside each 25-minute window.
- A run that takes more than 3 minutes posts a "Slow tick" WARNING, at most once a day. See how far apart
  runs really were with
  `log show --last 6h --predicate 'eventMessage CONTAINS "service inactive: com.coinfliplab.tick"' --style compact`
  (one line per finished run).
- With no bots listed and no positions the tick does nothing and prints nothing.
- The tick's heartbeat is the `last tick` time in the paper database, shown by `Q status` with its age. There
  is no separate health file. On a day the market is closed a tick only updates that time.
- A sleeping Mac costs the live record, not the research record. `Q monitor` scores every bot from final
  prices whether or not a tick ran. What a missed window loses is that day's logged decision (the proof that
  the live path decides what the backtest would) and the control bots' simulated trades.
- An order phase waits if an earlier close has not been booked yet or a held position has no fresh price.
- Shadow bots log decisions and are never funded. Control (coin-flip) bots trade in the simulator and are
  reported in their own table. Control bots are never mirrored to a broker.
- A suspension or a portfolio review stays in force until someone clears it with `Q review-clear`.
- The simulator allows fractional shares; a real small account trading in the auctions cannot. One share of
  SPY is about 7% of $10,000, so paper results will look a little better than a real account of this size.

## Everyday commands

    Q status                 # mode, today on the exchange calendar, kill switch, last tick and its age, last
                             # session's phases, data freshness, alerts, equity, each bot (stage, drawdown
                             # ladder, holdings, what its rules last asked for), open orders, Discord,
                             # scheduler, free disk
    Q report                 # write and print the path of the last session's daily report
    Q dashboard              # rebuild reports/dashboard.html (open the file from Finder; it is not a web server)
    Q monitor                # each bot since promotion against its own history and its coin-flip twins
    Q research status        # every hypothesis and its status; rewrites STRATEGY_REGISTRY.md
    Q data refresh           # re-download history and run the quality checks
    Q data second-source     # compare Yahoo's raw prices with nasdaq.com for the last ten years
    Q data price-check --since 2026-11-23   # the 21 funds' stored prices beside Alpaca's, session by session; it only
                             # reads. The nightly job compares the last ten sessions (docs/BACKUPS.md, last section)
    Q planted-edge           # how often the gates turn away a rule that really works: made-up prices, no counted
                             # try, about two minutes; the answer of 2026-12-25 is research/reports/planted_edge.md
    .venv/bin/python -m pytest   # all tests

## Start

1. Review `config/bots.yaml` (which bots, which stage) and `config/risk.yaml` (limits).
2. Dry run a past session in a sandbox (never touches the real paper book):
   `Q replay --date 2026-11-19 --fresh`
3. Install the tick: `ops/install.sh` prints exactly what it will do; `ops/install.sh --yes` does it.
4. Check: `launchctl print gui/$(id -u)/com.coinfliplab.tick | head -20` and `Q status`.

## Stop

- **Pause trading, keep everything else:** `Q kill --reason "why"`. No new entries; open positions are closed
  at the next auction. Undo with `Q unkill`. For the stock bot in its paper stage the kill switch works differently:
  it ends D09's paper stage at its next decision and closes nothing, and `Q unkill` does not bring the paper stage
  back (see "The stock bot's paper stage" below).
- **Remove the background job:** `ops/uninstall.sh`. The paper book, reports and data are left alone.
- **Pause or remove a scheduled Claude task:** in the Claude desktop app, click Scheduled in the sidebar,
  open one of the three "Coin-Flip Lab" tasks, and switch its Status to Paused or click Delete. Or ask Claude
  in any session to pause or delete `coinflip-morning-check`, `coinflip-evening-review` or
  `coinflip-weekly-research`.

## The sleeping laptop

launchd does nothing while the Mac sleeps, and a closed lid sleeps it. Options, your choice:
1. On market days keep the Mac awake, lid open, on power, from about 05:30 to 13:15 Pacific. On power this
   Mac is already set never to sleep when idle (checked 2026-11-21 with `pmset -g custom`; the display may
   still go dark, which is fine). On battery it sleeps after one idle minute. The window that matters most
   for the first two bots is 12:20 to 12:45 Pacific (09:20 to 09:45 on an early-close day), when they decide.
   On a month's last trading day keep it awake until about 14:30 Pacific: the two stock bots make the next
   month's list of stocks then ("The stock bots' S&P 500 members", below).
2. Schedule a wake (needs your password, so run it yourself):
   `sudo pmset repeat wakeorpoweron MTWRF 05:25:00` (remove with `sudo pmset repeat cancel`). The lid must
   still be open for the Mac to stay awake.
3. Later, move the tick to an always-on machine.

The first bots trade only in the opening and closing auctions and only a few days a month, so a missed day
means a skipped trade, nothing worse. The daily report says which windows were missed.

## Secrets (you do this; the assistant never sees them)

    ops/set-secret.sh DISCORD_WEBHOOK_URL
    ops/set-secret.sh ALPACA_PAPER_KEY_ID        # must start with PK (paper); anything else is refused
    ops/set-secret.sh ALPACA_PAPER_SECRET_KEY

Each reads the value from the keyboard without showing it and writes `.env` readable only by you. Then
`Q notify-test` sends a test message. Without a webhook, every message goes to `var/logs/notifications.jsonl`.
A message Discord did not take (no network, too many messages, its own error) waits in `var/logs/unsent.jsonl` and is
offered again on every tick for 48 hours, marked "sent late".

The Discord webhook was set by the owner on 2026-11-21 and tested. What arrives in that channel, all labelled
PAPER: a pre-open check on each trading morning, simulated fills (the control bots, until a real bot reaches
paper stage), warnings and errors (a skipped window, stale data, a drawdown limit), the daily report after
the close, and the notes of the Claude check-ins and the weekly research sprint. To send them somewhere else,
make a webhook in that channel and run the first command again; the new address replaces the old one.

Discord webhook: in your server, Server Settings > Integrations > Webhooks > New Webhook, pick the channel,
Copy Webhook URL. Anyone with that URL can post to the channel, so treat it as a password.

Alpaca paper account (optional; the local simulator works without it): sign up with an email at alpaca.markets,
stay on the paper account, create paper API keys, store them with `ops/set-secret.sh`, then set
`execution.alpaca_paper.enabled: true` in `config/system.yaml`. The local simulator stays the book of record
and orders are mirrored to Alpaca's paper endpoint. The adapter refuses any endpoint other than `https://paper-api.alpaca.markets` and any key that does not
start with `PK`. Things to know: paper fills are optimistic, dividends are not simulated (the lab credits
them itself), opening and closing auction orders must be whole shares and are cut off at 09:28 and 15:50 New
York time, and the default balance is $100,000 (the lab keeps its own $10,000 ledger and sizes orders from it).

## Claude sessions on a schedule

**What is installed (2026-11-21): three desktop scheduled tasks.** They appear under Scheduled in the Claude
desktop app, next to your other tasks, and each run shows up as its own session you can open and read.

| Task | When (Pacific) | What it does |
|---|---|---|
| `coinflip-morning-check` | weekdays about 05:45 (08:45 New York) | follows `prompts/morning-check.md`: runs `Q brief --kind morning --send` once and passes on what it printed |
| `coinflip-evening-review` | weekdays about 13:25 (16:25 New York) | follows `prompts/evening-review.md`: runs `Q brief --kind evening --send` once and passes on what it printed (since 2026-12-26; before that it read six commands and wrote the note itself) |
| `coinflip-weekly-research` | Saturdays about 10:00 | follows `prompts/weekly-research.md`: the research sprint, up to about two and a half hours |

Things to know about all three:
- They run only while the Claude app is open and the Mac is awake. When the app starts or the Mac wakes, the
  app runs one catch-up for the most recent run a task missed in the last seven days. So a "morning" check
  can arrive at 09:00, and the checklists judge by New York time, not by the time they were meant to run.
- They use your Claude usage like any session. The two check-ins are a few tool calls each. The research
  sprint is the expensive one. To make any of them cheaper, open the task, click the pencil, and pick a
  smaller model in the instructions box's toolbar.
- They were saved in **Bypass permissions** mode, because the session that created them was in it: a run
  does not stop to ask before a command, and nothing reviews it. That is what lets a run finish with nobody
  there. The limits are written in each task's prompt and in its checklist. To change the mode, edit the
  task (pencil icon) and choose another one in the same toolbar; in a lower mode a run may pause until you
  answer it in that run's session.
- Their working folder is `~/Desktop/Claude` (tasks created by Claude take the folder of the session that
  made them), so this project's `.claude/` hook, allow-list and agent files do not load for them. To make
  one run inside the lab instead, edit the task and pick `coinflip-lab` in your home folder in the
  **Local folder** row. That matters most for the research sprint, which is written to work either way.
- A daily check-in's message is written, recorded in `reports/ops/notes.md` and sent by `Q brief --send`. The research
  sprint records its result with `Q note ... --text -`, the text on standard input through a quoted heredoc
  (`<<'NOTE'`) so dollar signs survive the shell; a check-in does so only when `Q brief` itself fails. A daily run that
  ends in ERROR is told to send a push notification from the Claude app too; the research sprint sends one when it
  finishes.

The daily check-ins (`Q brief` alone prints the latest message without sending anything; `--date YYYY-MM-DD` an older one):
- One message for each session: a second run prints one line that says so and sends nothing. So does a morning run on a
  day the market is closed.
- The table: what each bot made today and so far, what the account it must beat made in the same days (its coin flips, or
  plain SPY of the same risk), and SPY over the same days. All after costs, with the interest on idle cash. For H004 and
  H007 that is the result of `Q monitor`, which counts what is earned beyond cash, plus the interest of the same days.
- While a bot is still working on the close the evening message waits, up to 35 minutes after the close, and then goes
  out as it stands. One that the Mac slept through is sent late, about its own day.
- A warning is told once, and again only while it is still true. What only you can end stands under "Needs you".

The weekly research sprint:
- It refuses to run on a trading day (a late catch-up on a Monday would refresh data mid-session), so a
  Saturday that was missed until Monday is skipped until the next Saturday.
- It may not touch the live side: no tick, promote or install commands, no edits to `config/`, `ops/`,
  `prompts/`, `.claude/` or the live code. Promotions are prepared and listed under "Needs you".
- It may not change a promoted bot's rules. `tests/test_promoted_frozen.py` and the `rules unchanged since
  promotion` text in `Q status` check that.
- It writes `reports/weekly/<date>.md` and copies it to `~/Desktop/Claude/coinflip-lab/weekly/`.
- **Rehearsal:** `touch var/SPRINT_DRY_RUN`, click Run now on the task, and it answers with a ten-line
  preflight and stops. Remove the file afterwards (`rm var/SPRINT_DRY_RUN`), or the real run will only
  rehearse too.

**Not scheduled: the monthly review.** Run it by hand by opening a Claude Code session in this folder and
saying "follow prompts/monthly-review.md", or ask for it to be scheduled.

**The other route: headless, from launchd.** `ops/claude-session.sh morning-check` runs one session with an
explicit allow-list, a model, a spending cap and a time limit; a tool call outside the allow-list is denied,
not asked. It is not in use: the terminal `claude` on this Mac is not signed in (checked 2026-11-21). To use
it, run `claude auth login` yourself in a terminal first, then check `claude auth status` now and then,
because subscription logins expire.

## When something goes wrong

| Symptom | What the system did | What to do |
|---|---|---|
| "data stale" alert, no orders | failed closed | `Q data refresh`; if Yahoo is down, wait: no data, no trades |
| "The price download is missing ..." | the day was put back from the stored file, so the bots read whole files | nothing, unless it comes back every day: then the source needs a look |
| "The price download was refused for ..." | it lacked more than five stored days, or was on another scale (a split in one file only), so the stored file was kept; the other funds went on | if it comes back every day, look at both; if the new one is right, move the stored file in `data/cache/daily/` aside and run `Q data refresh` |
| "the stored prices lack <day>" | the month-end bot stood aside: one of its funds lacks a day of the last 30, and that day's price can change what the bot would hold | `Q data refresh` after the close; if the day stays missing, the source needs a look |
| "A stored price file could not be read: ..." | the broken file was replaced by the new download | nothing; if it happens again, check the disk |
| "No run at all on <day>" | the Mac was off or asleep all day, or the program could not start; the close is booked late, no order is sent | nothing, if the Mac was off; else read `var/logs/tick.err.log` |
| "No bot can run: the lab's own program does not load" | no command of the live side works, so no bot runs | read `var/logs/live-import.log`; undo the last code change |
| A phase shows `skipped` | the window passed (Mac asleep or job not running) | nothing; check the sleep settings |
| "parity error" | today's orders differ from decisions recomputed on final data | read the daily report; suspend the bot (`Q kill`) until explained |
| A bot is `halved` or `suspended` | its drawdown passed a written limit | read its report; `Q review-clear --bot <id> --note "..."` only after a written review |
| Portfolio review flag set | portfolio drawdown reached 5% | all entries stopped; review, then `Q review-clear --note "..."` |
| Two ticks at once | the second one exits (lock file) | nothing |
| Disk nearly full | | `du -sh data var reports`; old logs in `var/logs` can be deleted |

Logs: `var/logs/tick.out.log`, `tick.err.log`, `notifications.jsonl`, `unsent.jsonl` (messages waiting to go out),
`live-import.log` (only when the program did not load). The paper book is `var/paper.db`, the
research ledger `var/lab.db`. Back them up by copying the files while no tick is running.

## The options bot (shadow, cards O01 and O02)

`docs/OPTIONS-BOT.md` is its page. Paper and shadow only: it records decisions and would-be fills of SPY puts and has
no order code. It runs in its own process, which the tick starts when one of its phases is due (09:50, 15:45, 16:20,
16:50 New York; 12:45 and so on on an early close). Its files are in `var/optionsbot/`, its log in
`var/logs/optionsbot.log`. It reads Alpaca's market data with the paper keys already stored, nothing else.

**Check.** `Q optionsbot status`: the cards (decision code unchanged, configuration matches its card), every book
and control with its value and open put, the clean-session count, active kill rules, suspensions, the last phases
and alerts. `tail var/logs/optionsbot.log` shows one line per run.

**Stop.**
- Move `config/optionsbot.yaml` aside (`mv config/optionsbot.yaml config/optionsbot.yaml.off`). The tick then finds
  no books and starts nothing; the ledger and the inputs stay as they are. Put the file back to resume: missed
  decisions are skipped (never made late) and the bookkeeping catches up.
- A run in progress finishes on its own within 25 minutes (its alarm).
- The kill rules suspend a baseline by themselves (exits only); nothing else is needed for that.

**Resume after a suspension.** Only on the owner's word: `Q optionsbot resume --owner-yes O01` (or `O02`). Kill rule
A then counts its peak from that day; rule C keeps the whole record.

**Recover.**
| Symptom | What the bot did | What to do |
|---|---|---|
| "DECIDE missed" | skipped, never made late; the books kept their puts; a put that expired was expired or assigned at the close | nothing; check the Mac's sleep |
| "nothing sold by N book(s)" | failed closed (no sale), with the reason | read the reason; a data problem clears itself, a configuration or fingerprint one needs a session |
| "the configuration differs from the card" or "the decision code changed" | no new sales until fixed (close-outs still run) | restore `config/optionsbot.yaml` or the code from git; a changed rule is a new card, never a silent re-seal |
| "self-check: the decision ... differed" | an incident, the session not clean | a bug until shown otherwise: read the incident (`var/optionsbot/state.db`, table `incidents`) |
| "the options bot raised ..." or "a run died" | the next run tries again; the fund bots were not affected | read `var/logs/optionsbot.log` |
| "the ledger could not be read" | nothing decided or booked | keep a copy of `var/optionsbot/state.db`, restore the last backup copy, and let the bot catch up |
| A kill rule asks the owner | the bot keeps running in shadow | the owner decides |

Backups: the nightly backup (docs/BACKUPS.md) copies `var/optionsbot/state.db` once it exists (from the bot's first
run) and, since 2026-12-25, the inputs folder (`var/optionsbot/inputs/`, the decisions' stored quotes).

## The stack bot (shadow, card H043)

`docs/STACK-BOT.md` is its page. Paper and shadow only: it keeps two pretend $10,000 books, the card's long-short stack
and a coin-flip control, has no order code and sends nothing (no Discord message, not even on failure). Card H043 is
REJECTED, so its line says UNPROVEN; its kill levels come from the counted run (`research/reports/H043/prelock.json`).
It runs in its own process, which the tick starts after a session's close (16:17 New York; 13:17 on an early close).
Nothing of it runs from 100 minutes before an open to 17 minutes after the close, by three locks: the tick's launcher
starts nothing then (and starts nothing at all when its own look fails), and the run itself (`Q stackbot tick`, even
typed by hand) refuses that window. A run for a session that is already complete does nothing and writes nothing. Its
files are in `var/stackbot/`, its log in `var/logs/stackbot.log`, and the tick hook's record of the day's errors in
`var/logs/stackbot-hook.json`. It reads Alpaca's market data with the paper keys already stored (stock bars, USO and
UUP) and the lab's stored fund files and ^IRX, nothing else. It is built switched off (`enabled: false`); the lead
switches it on after the merge checks.

**Check.** `Q stackbot status --line` is the day in one line (the daily message has its own, from the same ledger);
it always prints one line and exits 0, even when its own code cannot load (`Stack 2: ERROR: status unavailable
(<error type>).`). `Q stackbot status` shows everything (the config and its seal, both books, the sleeves, the next
open, the self-checks, the data, kill levels, restatements, the last runs and incidents). `tail var/logs/stackbot.log`
shows one line per run. A failure in the tick's hook writes one short line a day for each distinct error into the
tick's log (`stack bot: ...`), never a traceback.

**Try it.** `Q stackbot run --dry-run --as-of "YYYY-MM-DD HH:MM" [--no-download] [--positions-only]` runs on a clone of
`var/stackbot` (APFS copy-on-write, in `var/stackbot-dry-<pid>`, removed afterwards; where a clone is not possible, a
plain copy only if the disk keeps 2 GB free). Without `--no-download` it downloads, so it refuses from 07:50 to 16:17
New York on a session.

**Stop.**
- Move `config/stackbot.yaml` aside (`mv config/stackbot.yaml config/stackbot.yaml.off`) or set `enabled: false`. The
  tick then starts nothing and creates nothing; the ledger and the cache stay as they are. Put it back to resume: missed
  decisions are skipped (never made late) and the books catch up from the official prices.
- A run in progress finishes on its own within 25 minutes (its alarm).
- Kill levels and the twelve-month notice only raise a WARNING for a review: nothing suspends the bot.

**Recover.**
| Symptom on the line | What the bot did | What to do |
|---|---|---|
| "ERROR: config/stackbot.yaml could not be read (...)" | nothing runs; the tick's log has one line a day for it | fix the file (the line names the problem: an unknown key, `enabled: ture`, ...) |
| "Stack 2: ERROR: status unavailable (...)." | the status command itself failed, often because code it imports cannot load | run `Q stackbot status` to see the error; nothing else is affected |
| "ERROR: no decision: missed (...)" or "... its inputs were still incomplete ..." | no decision; the sleeve keeps its previous one; the session is not clean. A fund input seen missing and not there by 16:55 (13:55) fails the day's decision even if it comes later; on the first run's own decision day the first run moves to the next session | nothing; check the Mac's sleep, or the fund tick's refresh of the stored files |
| "ERROR: no decision (missing price: ... on ...)" or "WARNING: missing price: ..." | a price its rules read on an earlier day is not in the data. It refuses to decide until the price is back; the books carry on. A fund's stays on the line until then, a single stock's is said once | seen a day or more before a decision (each Friday; the month's last session): usually nothing, because every download asks for the whole history again. Seen on the decision's own evening: nobody asks Yahoo again before the 16:55 cutoff, so type `Q data refresh` before then (the market is closed). If it stays, look at the fund's file: `data/cache/daily/<FUND>.csv.gz`, or `var/stackbot/funds/` for USO and UUP. The nightly copy has the last two (`docs/BACKUPS.md`). A gap in one of the other thirteen means that Yahoo never delivered that day or that the file was damaged |
| "missing prices: 6 of 200 stocks on ..." (as ERROR on a decision day, else WARNING) | more than 2% of that day's stocks, or of the next session's list, have no bar on an earlier day. No decision until they are back; with the other stock data it waits until 07:50 | look at Alpaca's bars for that day. A listed stock that lacks 2026-11-30, the first session after the research files, is asked for all of them on the next evening; one that has that day and lacks a later one is not (docs/STACK-BOT.md, section 3). If the vendor never repairs it, every decision is refused until the day is more than 252 sessions old, about a year: ask the owner whether to accept that day |
| "ERROR: no decision (the top-200 list of ... could not be made: ...)" | the month's list of 200 stocks is made in the month-end's run, or in one until 07:50 New York the next session. The Mac slept through that, or a member's prices could not be fetched. Every decision that trades in that month is refused and the bot keeps what it holds; the next month-end makes the next list | on the month-end itself: wake the Mac before 07:50 New York on the next session, and one run makes it. Later: nothing (the tries on a Friday cannot succeed). To avoid it, have the Mac on for a few minutes after 16:17 New York on the month's last session |
| "no decision for N2 (missing volume: ... on ...)" | a sector fund's volume on a day N2 reads is missing or 0 (Yahoo's way of saying it has none). N2 alone makes no decision, at once and for that week; the other sleeves decide | as for a missing price; it leaves N2's stretch after 26 weeks |
| "ERROR: not booked (it waits for ...: ...)" | sessions are booked in order, so an earlier one that waits for its data holds this one back | the reason after the colon is the one to look at |
| "WARNING: the stored day ... could not be read" | that day's file in `var/stackbot/days/` is damaged; nothing waits for it | put the nightly copy back (`docs/BACKUPS.md`) |
| "ERROR: not booked (...)" | waits; retries at each tick (five tries, then every 20 minutes) | a data problem clears itself; a long one needs a look at Alpaca or the stored files |
| "no decision: the card file differs ..." or "... the rule code changed ..." | no new decisions until fixed; the books carry on | restore the card or the code from git; a changed rule is a new card, never a silent re-seal |
| "self-check: ..." or "a restatement ... could not be explained" | an incident; the session not clean | a bug until shown otherwise: read the incident (`var/stackbot/state.db`, tables `incidents` and `checks`). "the ... book's equity does not follow its accepted path" means a restatement's adjustment was lost or doubled |
| "a run ... died" or "hung and was stopped" | the next run continues | read `var/logs/stackbot.log` |
| "its ledger could not be read" | nothing decided or booked | keep a copy of `var/stackbot/state.db`; restore the nightly copy (`docs/BACKUPS.md`), or rebuild the books as `docs/STACK-BOT.md` section 10 says |

Backups: since 2026-12-25 the nightly backup copies `var/stackbot/state.db`, the day files, the decisions' inputs, the
USO and UUP files and the lists (`docs/BACKUPS.md`), all but the price cache, which the next run fetches again.

## The stock bot's paper stage (D09)

`docs/STOCK-BOT.md` section 10 is its page; `research/drafts/d09-paper/SPEC.md` the full specification. The stage is
recorded in `var/stockbot/state.db`, never set in `config/stockbot.yaml` (which says `stage: shadow` for good: any other
value is a hand edit, and the bot then acts in shadow, alerts, and the session is not clean). In stage paper D09's
closing trades become orders in the lab's own simulator, `var/stockbot/paper.db`, and the nightly check proves the
paper book equal to the shadow book to the cent. Nothing goes to Alpaca unless the mirror is switched on as well.

**Promote** (only on the owner's yes, between sessions: after the day's CHECK, about 16:50 New York):

    Q stockbot promote-to-paper                                  # prints the first check that fails, or what is missing
    Q stockbot promote-to-paper --owner-yes --owner-words "<his words, with their date>"

It refuses unless D09 has ten clean sessions in a row, is not suspended, its stage record is sound, its rule code is
sealed and unchanged, the mirror is off, the kill switch is off, every session is fully booked and the decision's run-up
(from 15:32 New York) has not started. It prints the promotion message and `recorded: stage event N, paper stage N,
effective YYYY-MM-DD`; the paper stage starts with that decision. `Q stockbot status` then shows `stage PAPER since ...`.

**Stop** (on the owner's word; nothing else is checked): `Q stockbot back-to-shadow --owner-yes [--owner-words "..."]`.
No orders from the next decision that has not run. The mirror sells nothing on its own: what it bought stays in the
Alpaca paper account until the owner closes it in Alpaca's dashboard (`status` lists it).

**The kill switch** (`Q kill`): at the start of the next paper decision the bot records a return to shadow (cause
`kill_switch`), places no order, closes nothing and posts a warning. That session still counts as clean. `Q unkill` does
not restore paper: that needs ten clean sessions in a row and a new promotion on the owner's yes.

**The Alpaca paper mirror** (a separate yes, after the promotion):
1. `Q stockbot mirror-check` (reads only; sends nothing). It must say `keys: found (values never shown)`, the account
   `ACTIVE`, trading allowed, and `fit: ... OK` (equity of at least $60,000.00), and exit 0.
2. In a commit, set `alpaca_paper_mirror: {enabled: true, owner_words: "<his yes, with its date>"}` in
   `config/stockbot.yaml`. `execution.alpaca_paper.enabled` in `config/system.yaml` must stay false (the fund side's
   mirror treats the whole account as its own; D09's mirror sends nothing while it is on).
3. It starts at the next decision, at 5 times the book in whole shares, holding nothing at first and building to about
   20 positions over 10 sessions. It never sells positions bought before it started, never sends at or after 15:49:30
   New York or on an early-close day, and never touches the owner's own positions in that account.
4. Off: set `enabled: false` again in a commit. It sends nothing more; what it holds stays in the account.
Every mirror problem is a WARNING ("Alpaca paper mirror: ... on DATE") and never makes a session not clean.

**Recover.**
| Symptom | What the bot did | What to do |
|---|---|---|
| "the paper book differed from the shadow book" (ERROR) | the session is not clean; an incident `paper:parity`; back to shadow from the next decision | a bug in the paper path or its data until shown otherwise: read the alert and the incident (`var/stockbot/state.db`, table `incidents`; `var/stockbot/paper.db`, table `parity`), fix it in a reviewed change, wait for ten clean sessions in a row, then ask the owner before promoting again |
| "paper orders not placed" (ERROR) | the decision stands in the shadow book; nothing was sent; back to shadow from the next session | as for a parity error: read the alert, fix, ten clean sessions, the owner's yes |
| "the paper book of DATE could not be updated" (WARNING) | the shadow close is booked; the self-check tries the paper book once more | nothing, unless the self-check then reports a parity error |
| "the stage record has a problem" (ERROR) | acts in shadow, the session not clean | restore `stage: shadow` in `config/stockbot.yaml`, or `var/stockbot/state.db` from the last backup if the table was edited; never edit `stage_events` by hand |
| "Alpaca paper mirror: ... on DATE" (WARNING) | the paper book is not affected | read the detail; `Q stockbot mirror-check` shows the account (reads only) |
| "Alpaca paper mirror refused its keys or address" (ERROR) | nothing was sent | check what `ops/set-secret.sh` stored: only a paper key (PK...) is ever used |
| a mirror order `rejected` with "Alpaca refused it (HTTP 5xx)" | recorded as refused and final: never looked up again | if Alpaca's dashboard shows that order filled after all, the mirror never sells those shares; close them there |

## The stock bots' S&P 500 members

On a month's last session the two stock bots rank the next month's 200 stocks from the index's members (Stack 2 from
16:17 New York, D09 from 16:40; 13:17 and 13:40 on an early close). The members are the research's list, which ends on
2026-08-18, and the changes since then in `data/reference/sp500/live_changes.csv` (`docs/STOCK-BOT.md`, section 3).

The Mac should be awake then, until about 17:30 New York (14:30 Pacific). If it sleeps until 07:50 New York on the next
trading day, the stack bot has no list and makes no decision for the month. If it sleeps until after that day's open, D09
makes its list on waking, but may buy nothing that day: a new stock's years of 15-minute bars are downloaded only while
the market is closed.

The file goes up to 2026-12-21. To bring it up to date:

1. Look at the source, https://github.com/fja05680/sp500, for a commit newer than the one in
   `data/reference/sp500/README.md`. Downloading and using a newer copy each need the owner's yes.
2. Print the file with the new rows, with the last session of the month whose evening shall use them first:

       .venv/bin/python -m qlab.stockbot.members "<S&P 500 Historical Components.csv>" --from YYYY-MM-DD

   It writes nothing. It refuses a copy that names other members on 2026-08-18 than the lab has, or that no longer has a
   change the lab uses.
3. On a branch: put what it printed into `live_changes.csv`, the copy's commit and hash into the README beside it, and a
   line for the new month into `SOURCE` in `tests/test_live_members.py`. Full suite, review.
4. Merge before that evening's run. A row that goes in later must name the next month's last session instead: otherwise
   the list the bots have already made would lose the stocks that left, in the middle of its month.

If the tool refuses the copy, it names the stock and the day. A change later than the new month's first session: take an
older copy, or wait for the next month-end. A change the lab has and the copy no longer has: the source has corrected it.
Look it up, correct that row by hand on the same branch (its `used_from` stays) and run the tool again. A stock that comes
back after it left needs a key of its own, and that is a change to the code.

No message says how old the list is. The Saturday sprint's look at bank entry W003 does.

| Symptom | What the bots did | What to do |
|---|---|---|
| `MembersError` in an alert of D09 or on the stack bot's line | stopped, on any day and not only at a month's end: D09 neither buys nor sells, and neither bot books the day | put the file back as it is in git: `git -C ~/coinflip-lab checkout -- data/reference/sp500/live_changes.csv`. The next run goes on by itself; a decision that was missed stays missed |
| "REFRESH of DATE incomplete" on a month's last evening, naming a stock that has just joined | no new list yet: nothing of that stock is stored, so D09 waits for its first prices and tries again until 07:50 New York (04:50 Pacific) on the month's first trading day; then it makes the list without the stock. The stack bot waits as long for every member's prices, but then has no list and makes no decision for the month | nothing, if a later try works. If the ticker is wrong, correct its row before that hour |
| "the list of MONTH was made without TICKER" (WARNING) | Alpaca gave no price of that member, so D09 could not rank it. Its list stays without the stock for the month | check the ticker before the next month-end |

## Uninstall everything

    ops/uninstall.sh                 # the tick
    # in the Claude app, Scheduled: delete the three "Coin-Flip Lab" tasks
    cd ~ && rm -rf ~/coinflip-lab    # the whole project (your choice; nothing else on the Mac depends on it)
