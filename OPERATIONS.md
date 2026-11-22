# Operations runbook

Everything here is **paper trading**: simulated orders in a local book, no real money, no live brokerage.
Run commands from `~/coinflip-lab`. `Q` below stands for `.venv/bin/python -m qlab.cli`.

## What runs, and when

| Layer | What | How it is started | Needs |
|---|---|---|---|
| The tick | Deterministic Python, no AI. Decides from New York time and the exchange calendar which phase is due. | launchd job every 5 minutes (`ops/install.sh --yes`) | Mac awake, you logged in |
| Claude sessions | Morning check, evening review, weekly research, monthly review (`prompts/`) | Desktop scheduled tasks, or `ops/claude-session.sh` from launchd | Mac awake; Claude signed in |
| You | Accounts, keys, approvals, anything about real money | by hand | |

**Nothing is installed until you say so.** `Q status` shows `scheduler: not installed` until then.

Tick phases (New York time; the calendar's real close is used, so 13:00 on early-close days):

| Phase | Window | Work |
|---|---|---|
| Pre-open | 60 to 12 min before the open | refresh data, check the last bar is the previous session, compute today's positions, queue opening-auction orders |
| Post-open | 5+ min after the open | record opening fills |
| Pre-close | 40 to 15 min before the close | compute tonight's positions, queue closing-auction orders |
| Post-close | 10+ min after the close | record closing fills, mark to market, parity check, daily report, digest |

In Pacific time on a normal day: pre-open 05:30 to 06:18, post-open from 06:35, pre-close 12:20 to 12:45,
post-close from 13:10. A window that passes while the Mac is asleep is **skipped and logged, never chased**.

Behaviour worth knowing:
- With no bots listed and no positions the tick does nothing and prints nothing.
- An order phase waits if an earlier close has not been booked yet or a held position has no fresh price.
- Shadow bots log decisions and are never funded. Control (coin-flip) bots trade in the simulator and are
  reported in their own table. Control bots are never mirrored to a broker.
- A suspension or a portfolio review stays in force until someone clears it with `Q review-clear`.
- The simulator allows fractional shares; a real small account trading in the auctions cannot. One share of
  SPY is about 7% of $10,000, so paper results will look a little better than a real account of this size.

## Everyday commands

    Q status                 # mode, kill switch, last tick, equity, each bot, open orders, Discord, scheduler
    Q report                 # write and print the path of the last session's daily report
    Q dashboard              # rebuild reports/dashboard.html (open the file from Finder; it is not a web server)
    Q monitor                # each bot since promotion against its own history and its coin-flip twins
    Q research status        # every hypothesis and its status; rewrites STRATEGY_REGISTRY.md
    Q data refresh           # re-download history and run the quality checks
    Q data second-source     # compare Yahoo's raw prices with nasdaq.com for the last ten years
    .venv/bin/python -m pytest   # all tests

## Start

1. Review `config/bots.yaml` (which bots, which stage) and `config/risk.yaml` (limits).
2. Dry run a past session in a sandbox (never touches the real paper book):
   `Q replay --date 2026-11-19 --fresh`
3. Install the tick: `ops/install.sh` prints exactly what it will do; `ops/install.sh --yes` does it.
4. Check: `launchctl print gui/$(id -u)/com.coinfliplab.tick | head -20` and `Q status`.

## Stop

- **Pause trading, keep everything else:** `Q kill --reason "why"`. No new entries; open positions are closed
  at the next auction. Undo with `Q unkill`.
- **Remove the background job:** `ops/uninstall.sh`. The paper book, reports and data are left alone.
- **Remove a scheduled Claude session:** delete it in the Claude desktop app (Code tab, Scheduled), or unload
  its launchd job if you used the headless wrapper.

## The sleeping laptop

launchd does nothing while the Mac sleeps, and a closed lid sleeps it. Options, your choice:
1. On market days keep the Mac awake, lid open, on power, from about 05:30 to 13:15 Pacific.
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

Prompts are in `prompts/`. Two ways to run them; both need the Mac awake.

**A. Desktop scheduled tasks (simplest, visible in the app).** In the Claude desktop app: Code tab >
Scheduled > new task, "Only on this computer", working folder `~/coinflip-lab`, prompt = "Follow
prompts/morning-check.md" (and so on). They run only while the app is open. Suggested times (Pacific):
morning check 05:45 on weekdays; evening review 13:20 on weekdays; weekly research Saturday 10:00; monthly
review first Saturday 13:00. Use a cheap model for the two daily ones.

**B. Headless, from launchd.** `ops/claude-session.sh morning-check` runs one session with an explicit
allow-list, a model, a spending cap and a time limit. A tool call outside the allow-list is denied, not
asked. Check `claude auth status` now and then: subscription logins expire.

Either way, each session writes its summary with `Q note ...` to `reports/ops/notes.md` and to Discord.

## When something goes wrong

| Symptom | What the system did | What to do |
|---|---|---|
| "data stale" alert, no orders | failed closed | `Q data refresh`; if Yahoo is down, wait: no data, no trades |
| A phase shows `skipped` | the window passed (Mac asleep or job not running) | nothing; check the sleep settings |
| "parity error" | today's orders differ from decisions recomputed on final data | read the daily report; suspend the bot (`Q kill`) until explained |
| A bot is `halved` or `suspended` | its drawdown passed a written limit | read its report; `Q review-clear --bot <id> --note "..."` only after a written review |
| Portfolio review flag set | portfolio drawdown reached 5% | all entries stopped; review, then `Q review-clear --note "..."` |
| Two ticks at once | the second one exits (lock file) | nothing |
| Disk nearly full | | `du -sh data var reports`; old logs in `var/logs` can be deleted |

Logs: `var/logs/tick.out.log`, `tick.err.log`, `notifications.jsonl`. The paper book is `var/paper.db`, the
research ledger `var/lab.db`. Back them up by copying the files while no tick is running.

## Uninstall everything

    ops/uninstall.sh                 # the tick
    # delete any scheduled Claude tasks in the app
    cd ~ && rm -rf ~/coinflip-lab    # the whole project (your choice; nothing else on the Mac depends on it)
