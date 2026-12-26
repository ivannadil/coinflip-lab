# The stack bot (card H043, "Stack 2"): an operator's page

Written 2026-12-12 for the build of `research/drafts/stack-2/BOT-SPEC.md` and the lead's decisions on it
(`research/drafts/stack-2/BOT-SPEC-DECISIONS.md`). **Paper only, shadow only.** The bot records decisions and books of
pretend money. It cannot place an order: it has no order code and no notifier, and its only network path is the data
fence (`qlab/data/minute.py`, through D09's feed functions), which refuses every trading path and host. It sends
nothing anywhere: the daily message (`qlab brief`) reads its ledger, and `qlab stackbot status --line` prints its day in
one line. The card is
labelled **UNPROVEN** unless `var/lab.db` says it passed its gates; only its research record can change that.

The rules come from the card, `research/hypotheses/H043-long-short-stock-stack.md`. Where this page and the card
differ, the card wins; where it and the decisions page differ, the decisions page wins. The build's own readings are in
`research/drafts/stack-2/BOT-BUILD-NOTES.md`.

## 1. What it is

Two books of pretend money, $10,000 each:

| Book | What it holds |
|---|---|
| `stack` (the card's book) | The card's nine sleeves (SP06, SP11, SP12, SP19, SP27, SE05, N1, N3 monthly; N2 weekly), each long-short and beta-neutral at 1/9 of capital, netted into one book with the card's band, cap, Rule 201 and stopped-trading rules (R5 to R9) |
| `control` | One coin-flip twin of the whole stack, drawn live: each real spell (a key's run in a sleeve's leg) is matched by a random key from the same choice set, held for exactly as long as the real spell; sizing, netting, costs and every rule are the book's |

Positions are signed weights of each book's equity, shown as fractional shares. The arithmetic is the research
engine's (`qlab.stocks.ls_engine.run_ls`), applied forward: per side max(0.15 bp, the key's half-spread) + 0.35 bp at
the opening auction, a 1% a year borrow fee and no interest on short-sale cash (calendar days / 360, at night),
dividends paid by shorts through total-return nights.

**The control's one difference from the card's G3 twin**: its draw checks eligibility only at the spell's start (the
choice set at that decision, minus what the control's same sleeve holds at the previous decision or at this one),
because a live spell's length is not known yet. So a control key can leave the choice set during a spell and is held
until the real spell ends. One generator, `numpy.random.default_rng([43, 3])`, serves the whole life; its state is
stored before and after each decision day's draws.

## 2. The day (New York time; the exchange calendar decides sessions and early closes)

| Time (full day / early close) | What |
|---|---|
| 07:50 / 07:50 | The last moment a run may start before the open, and the decision deadline of the previous session |
| 09:30 | Open: the queued orders "fill" at the official open, booked in the evening from the daily bar's `o` |
| 16:00 / 13:00 | Close |
| 16:10 / 13:10 | The fund tick refreshes the stored Yahoo fund files and ^IRX |
| **16:17 / 13:17** | **The run of the session is due**; the tick starts it within two minutes; it usually takes under a minute |
| 16:25 | The evening review runs `qlab brief`, which reads this bot's ledger |
| 16:55 / 13:55 | The fund cutoff: a decision whose fund input is missing, or was seen missing and is still undecided, is FAILED |

- **No run starts** from 100 minutes before an open to 17 minutes after the close of a session. So it never works during
  market hours or next to another bot's order window. Runs, retries and catch-up happen in the evening, the night and
  the early morning. Three checks hold this: the tick's launcher starts nothing in that window (and starts nothing at
  all when its own read-only look fails), `qlab stackbot tick` refuses it whoever starts it, and the bot's run refuses
  it again before it reads or writes anything.
- **A complete session is never run again.** Once its data, decision and booking are done, a run for it returns at
  once: nothing downloaded and not one byte of the ledger written.
- **One run per session does, in order:** store the day's data; on a decision day (a month's last session: the eight
  monthly sleeves; a week's last session: N2) decide on data up to the close, store the decision's inputs, draw the
  control, and replay both from the stored file; book every session not yet booked (yesterday's queue filled at the
  official open, both books marked to the official close); queue the next open's changes; run the self-checks.
- **A missed decision is never made late.** No run before the deadline: SKIPPED. A run tried with incomplete inputs:
  FAILED. A fund input is the exception that cannot wait until the deadline: if a run saw it missing and the decision
  is not made by the fund cutoff (16:55, or 13:55), the decision is FAILED, even if the input arrives later. In the 10
  minutes before the cutoff such a decision gets a look every 4 minutes, past the retry backoff. The sleeve keeps its
  previous decision ("carries") and the session is not clean.
- **Catch-up.** After a sleep the next run books every missed session from the official prices, oldest first. A session
  booked after the next session's open is not clean.
- **The first run** is after the close of the first session on or after `start` (`2026-12-15`). It makes the decisions
  in force (the latest month-end's and the latest week-end's), books nothing, and the first open after it buys every
  position in force (with its entry cost; no night). On its own decision day it keeps the same fund cutoff: if it fails
  there, it moves to the next session, whose decisions in force pass over the failed day (the previous month-end or
  week-end carries).
- **The year boundary** works: a year with no stored bars yet is an empty year in the bot's panel source.

## 3. Data (criterion (f) only; no new source)

| What | From |
|---|---|
| Stock daily bars (raw, split-, dividend- and all-adjusted) and stock and fund 15-minute bars | Alpaca, through D09's feed functions, into `var/stackbot/cache` |
| Corporate actions | derived from the adjusted closes; never asked for |
| SPY, IEF, HYG, GLD and the nine sector funds | the lab's stored files `data/cache/daily/<SYMBOL>.csv.gz` (read only) |
| USO and UUP | Alpaca's daily bars, into `var/stackbot/funds/` |
| ^IRX | the lab's stored file and its manifest entry (read only) |
| The top 200 | `top200.csv`, then the bot's own `var/stackbot/top200_live.csv` (ranked on month-ends with D09's ranking code, from D09's members: `docs/STOCK-BOT.md`, section 3) |

A run asks Alpaca for 18 to 20 requests on an ordinary day, and its first one asked for 153 (100 tickers a request,
paged). From January 2027 on it is up to about 28, because a stock that joined the index after the research files were
made is asked for from 2016 each time. The bot never reads D09's files (`var/stockbot/`) and never writes `data/cache/`.

**Inputs needed to book a session**: the cache holds it complete; at most 2% of the wanted stocks lack a daily bar (the
rest carry, as halts); ^IRX refreshed after the previous close; the data assembled. **To decide**, also: all 15 signal
funds have the session (the stored files' row, Alpaca's USO and UUP bar), the top-200 list of the next session's month,
the next session blank, the config sound, and on a week-end the share-basis check of the sector funds' volume (a
failure there fails N2 only).

**The list is made on the month-end only**, in the run of that evening (it still can be until 07:50 the next session). If
the Mac sleeps through all of that, or a member's prices cannot be fetched at any try, the month has no list. Since
2026-12-25 every decision that trades in that month is then refused, N2's on a Friday too: `no decision (the top-200 list
of 2027-01 could not be made: it is not in the live data)`. The bot keeps what it holds until the next month-end, whose
run makes the next list. Before this, N2 would have seen no stock at all, sold what it held and called that a decision
(B054; it never happened). One case is still open: N3 also reads the list of three months before the new one, so after a
missing January list it would find no stock on 2027-03-31 (`research/bank/2026-12-24-sweep.md`).

**Earlier days count too** (since 2026-12-25, the owner's yes; `BOT-SPEC-DECISIONS.md` item 8). The rules read a year of
prices, so a decision is also refused when an earlier price they read is missing, and the refusal names it, for example
`no decision (missing price: XLK on 2026-12-16)`:

| Missing | Which decisions | What happens |
|---|---|---|
| the close of any of the 15 signal funds on one of the 252 sessions before | the eight monthly sleeves (and N2 on the same day) | as a fund missing on the day itself: it waits until 16:55 (13:55 on an early close), then no decision |
| SPY's close on one of those sessions, or a sector fund's close at the end of the week before | N2 on its own | the same |
| a sector fund's volume in N2's own week or the 26 weeks before: missing on an earlier day, or 0 (which is how Yahoo says it has none) on any of them | N2 only; the monthly sleeves read no volume | N2 is not decided, at once; the others are |
| the bars of more than 2% of the stocks on one of the 252 sessions before: of that session's list, or of the next session's list, which the decision chooses from | all of them | it waits, with the other stock data, until 07:50 the next session |

A price that none of the day's rules reads never stops them; one that a single sleeve reads stops all of that day's
sleeves, because they decide together. A single stock without a bar is normal (a halt) and the rules handle it. What the
bot decides on whole data did not change. On the 289 decision days of the 2017 to 2021 research data, the only ones it
would have refused are the 11 after 2021-10-25, a day on which the stored bars of 119 of 200 stocks are missing (the data
end two months later); none of its first four live decisions had a gap.

**A day the vendor never repairs** stops every decision until it is more than 252 sessions old: about 59 decisions,
twelve month-ends among them. The sleeves keep their last choices for that year, unless the owner says to accept the day.

**The month's new stocks** get the 15-minute bars of every session after the research files (which end on 2026-11-27),
as the approved spec says (7.3), not those of the month-end alone (B053). A quiet day without them counts as a day
without a price (the outage rule: no 15-minute bars and under 40% of the usual volume). The half day of 2026-12-24 is such
a day for six of the seven stocks that January's list will probably add, so without their bars every decision from the
month-end of 2026-12-31 on would be refused, for about a year. A listed stock whose bars start later than that first
session, because it joined the list before this repair, is caught up on the next evening. Two rare gaps are left, the
first from the month-end of 2027-01-29 on: a stock that comes back to the list and whose request fails on the month-end
keeps the days it was away (`research/bank/2026-12-24-sweep.md`).

## 4. The books in one session

    night_net = sum H- x night - L- x rfn - borrow      E_open  = E_prev x (1 + night_net + rfn)
    day_net   = sum H  x day   - trading cost            E_close = E_open x (1 + day_net)

`H-` is held over the night, `H` over the day, `L-` the long side, `rfn = rf(s-1) x c(s) / 360` with c(s) calendar days.
The bot books these from `run_ls` and checks them every night against the same formulas written out by hand. Fills: for
every key whose weight changes, `value = |change| x E_open`, `shares = value / official open`, the rate and the cost.
Shares shown at a close are re-stated from the weight. **Restatements**: every run recomputes both books' whole paths;
a difference from what was booked (a stopped stock found five sessions late, revised data) is booked as an adjustment
to the next session's starting equity, with its cause (`stopped trading`, `data revised`, or `unexplained`, which makes
the session not clean). Booked rows are never edited. The restatement is recorded first and stays pending until a
booking applies it, in that booking's own transaction, so a run that fails in between loses nothing and applies
nothing twice. The session that applies it carries the restated loss or gain in its `daily_net` (in excess of cash),
so the kill levels' drawdown counts it.

## 5. Self-checks and the clean count

- **Exact replay** (each decision, same run): the stored inputs' sha256, the decision again on them with a new instance
  of the rules, and the control's draws again from the stored generator state.
- **Stored replay** (the next run): the decision's window rebuilt from the cache as it now stands. Equal data must give
  equal decisions (otherwise a bug); revised data are an incident in the watch lane.
- **Reconciliation** and **engine identity** of every booked session of both books.
- **The accepted path**: after each booking, each book's equity must equal $10,000 compounded over its accepted path
  (the booked fractions, as restated). A restatement whose adjustment was lost or doubled breaks it: an incident and the
  session is not clean.
- **Revisions**: each booked session's day file (`var/stackbot/days/`) against the next run's data.
- **Missing prices**: every run looks at the prices the next decision will need and at every day file of the year. What
  is missing, or was there and has disappeared, becomes a WARNING on the line (section 6) and an incident.
- **Vendor check**: USO and UUP, Alpaca against the stored Yahoo files (99% of days within 50 bp on the close and 10 bp
  on the return). Shown in status; never stops a decision.
- **Clean session**: booked before the next open; its decision (if any) made with complete inputs before the deadline;
  every replay, reconciliation and engine check passed; no unexplained restatement; the config sound at its run.
- **Kill levels** (from the counted run's `prelock.json`, `drawdown_1y` p95 and p99, once it exists) and **the
  twelve-month notice** (behind the control at 12 month-ends running) raise a WARNING on the line for a review. They
  never stop the bot and never change a rule.

## 6. The line and the status

`Q stackbot status --line` prints exactly one line, for example:

    Stack 2 [SHADOW, UNPROVEN] 2026-12-17: 78 long / 74 short (gross 61%); today +0.12% (control -0.05%); since start +0.8% vs control +0.3% (since 2026-12-16).

It says `ERROR: <reason>` when the session is not clean (a missed or failed decision, a self-check that differed, an
unexplained restatement, a config problem) or not booked, `rebalances at the open of <date>` on a decision day, and
`WARNING: ...` for a kill level, the notice or a missing price. A fund's price, too thin an earlier session or a day file
that cannot be read stays on the line every evening until it is back, because a decision will need it. A single stock's
price that disappeared is said once, on the evening it is first missed, and stays in the full status. `restated (see
status)` means a booked value moved by a cent or more that evening; smaller ones, which come with nearly every
download, are kept in the ledger and counted in the status. An unexplained one is an ERROR whatever its size. A
`config/stackbot.yaml` in place that cannot be read is `Stack 2
[SHADOW, UNPROVEN]: ERROR: config/stackbot.yaml could not be read (<why>).`, never "stopped". It writes nothing,
downloads nothing and exits 0 even for an ERROR; if it fails itself (its code cannot load, say), it prints `Stack 2:
ERROR: status unavailable (<error type>).` and still exits 0.
`Q stackbot status` prints the full state: the config and its seal, the first run, both books, costs, each sleeve's
last decision, the next open's queue, the self-checks, the data, kill levels, the notice, restatements, the control's
draws, the last runs and incidents.

## 7. The ledger and the files (`var/stackbot/`)

| Path | What |
|---|---|
| `state.db` | the ledger (SQLite): decisions and legs, control spells and generator states, held weights, fills, marks, positions, queue, blocked changes, restatements, stops, checks, incidents, flags |
| `cache/` | the bot's Alpaca downloads (D09's layout) |
| `funds/` | USO's and UUP's daily bars |
| `days/<date>.csv.gz` | each booked session's data as the bot booked it |
| `inputs/<date>.npz` | each decision's window (the last 20 decision days are kept) |
| `top200_live.csv` | its own monthly top-200 lists |
| `lock`, `last_start.json`, `last_finish.json` | its run's lock and run files |

Its log is `var/logs/stackbot.log`, one line per run. The tick hook keeps the day's errors, as short hashes, in
`var/logs/stackbot-hook.json`, so that each distinct error is one line a day in the tick's log. A dry run works in
`var/stackbot-dry-<pid>` and removes it. Since 2026-12-25 the nightly backup copies everything above but `cache/` and
the run files (`docs/BACKUPS.md`).

## 8. Its own process

The fund tick (`qlab/live/tick.py`, every 2 minutes) calls `_stack_bot` right after the options bot. It looks,
read-only, at whether a run is due and, if so, starts `qlab stackbot tick` as its own process and returns at once. That
process takes `var/stackbot/lock`, starts no step after 10 minutes (the next run continues), is stopped after 25, and a
later tick kills a run stuck for 30 minutes of awake time (only if it really is a stack-bot run), at any hour. A failure
of the hook (a config that cannot be read, a look that fails) is kept in the tick's result and logged as one short line
a day for each distinct error, never a traceback; a failure of a run is in the stack bot's ledger and log. Either shows
on the line. It never fails or delays the fund bots, D09 or the options bot, and it sends no Discord message.

## 9. Commands (`Q` = `.venv/bin/python -m qlab.cli`)

    Q stackbot status                 # the full state; reads only
    Q stackbot status --line          # the day in one line; reads only
    Q stackbot tick                   # one run of whatever is due (the fund tick starts it); refuses 07:50 to 16:17
    Q stackbot run --dry-run [--as-of "YYYY-MM-DD HH:MM"] [--no-download] [--positions-only] [--ledger PATH]
                                      # on a clone of its files, removed afterwards: prints what it would record
    Q stackbot seal                   # prints the behaviour fingerprint and the card's sha256; writes nothing

`--positions-only` is required for an `--as-of` on or before 2026-11-27: no return of the card is ever computed on its
research or lockbox data. `--no-download` reads only stored data; without it the dry run downloads, so it keeps the
bot's hours and refuses from 07:50 to 16:17 New York on a session (by the wall clock). Its copy is an APFS clone of
`var/stackbot` (copy-on-write: no space until a file changes) in `var/stackbot-dry-<pid>`; where a clone is not
possible it makes a plain copy only if the disk keeps 2 GB free afterwards, else it refuses.

## 10. Stop, resume, recover

- **Stop**: `mv config/stackbot.yaml config/stackbot.yaml.off` (or `enabled: false`). The tick then starts nothing and
  creates nothing; the line says "stopped". **Resume**: put it back. Missed decisions are never made late; the books
  catch up from the official prices.
- **"no decision: ... differs from the sealed one" / "the rule code changed"**: the bot makes no decision until a
  reviewed commit restores the card or the code. A changed rule is a new card, never a re-seal.
- **"not booked (...)"**: the data are incomplete; the bot retries at every tick for five tries, then every 20 minutes,
  and catches up when the data are there.
- **"a restatement ... could not be explained"** or **"self-check: ..."**: a bug until shown otherwise; read the
  incident (`incidents` and `checks` tables).
- **"no decision (missing price: ...)"** or **"WARNING: missing price: ..."**: see the row in `OPERATIONS.md`. The bot
  decides again by itself when the price is back before the cutoff.
- **"its ledger could not be read"**: keep a copy of `var/stackbot/state.db` and restore the latest nightly copy
  (`docs/BACKUPS.md`).
- **The ledger is lost** and no copy exists: the books are rebuilt from the stored data. Stop the bot, move the damaged
  folder aside, and replay every session from the first run on the stored data into a fresh folder (the same rules,
  the same control seed, the same order of draws, so the same decisions and books, except where data were revised
  after a decision):

      .venv/bin/python - <<'PY'
      import pandas as pd
      from qlab import cal
      from qlab.stackbot import bot, clock, config, data
      cfg = config.load()
      b = bot.StackBot(cfg, "var/stackbot.rebuilt", data.StoredProvider(own_funds=True))
      for s in cal.sessions("2026-12-15", pd.Timestamp.now().normalize()):   # from the first run's session
          if clock.run_time(s) < pd.Timestamp.now(tz="America/New_York"):
              b.run(clock.run_time(s) + pd.Timedelta(minutes=1))
      b.close()
      PY

  First copy `cache/`, `funds/` and `top200_live.csv` from the old folder into `var/stackbot.rebuilt/`. Decisions the
  live bot missed (SKIPPED or FAILED; each is a line in `var/logs/stackbot.log`) must be skipped in the replay too:
  run those sessions after their deadline instead. Then compare with the log and the day files, and move the rebuilt
  folder into place.
