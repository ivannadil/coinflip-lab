# Backups

Added 2026-12-04 on the owner's yes ("Yes, add backups"). Until then no copy of the lab's records existed anywhere.
The 2026-12-04 research sprint found that.

## What is copied, and why

Three files hold everything the lab cannot rebuild, a fourth once the options bot has run, a fifth once the stock bot
has been promoted to its paper stage, and a sixth once Stack 2 has run:

| File | What it holds |
|---|---|
| `var/lab.db` | every research trial, its verdict and every lockbox look. This is the count of tries that keeps the lab honest. |
| `var/paper.db` | the fund bots' paper book |
| `var/stockbot/state.db` | the stock bot's book, its decisions and its self-checks |
| `var/optionsbot/state.db` | the options bot's books, decisions and checks. Optional (added 2026-12-05): it exists from the bot's first run, and until then the manifest lists it as `missing` without failing the copy. A copy that exists and fails its check still fails it. |
| `var/stockbot/paper.db` | the stock bot's paper book (its orders, fills, positions, marks, parity checks and the Alpaca paper mirror's records), copied as `stockbot-paper.db`. Optional (added 2026-12-11) like the options bot's: it exists from the stock bot's first promotion to stage paper; until then the manifest lists it as `missing` without failing the copy, and a copy that exists and fails its check still fails it. |
| `var/stackbot/state.db` | Stack 2's two books, its decisions, the control's draws and its self-checks, copied as `stackbot-state.db`. Optional (added 2026-12-25 on the owner's yes) like the two above. |

Each one is copied with SQLite's online backup, which stays consistent even while the tick is writing. Then it is
checked with `PRAGMA integrity_check`. Alongside them, `extras.tar.gz` holds the small running output git does not
keep: `reports/daily`, `reports/ops`, `var/logs/notifications.jsonl`, `var/stockbot/top200_live.csv`,
`var/stockbot/cache/today` (the bars each decision read), `var/stackbot/top200_live.csv` and `var/stackbot/funds`
(Stack 2's USO and UUP prices). `manifest.json` lists every file with its size and sha256, the checks and the lab's git
commit.

**Files that never change are copied once** (added 2026-12-25). Three folders hold files that are written once:

| Folder | What it holds |
|---|---|
| `var/stackbot/inputs` | the prices each Stack 2 decision read (about 2.5 MB each; the bot keeps the last 20) |
| `var/stackbot/days` | the prices each of its sessions was booked on (about 6 KB each) |
| `var/optionsbot/inputs` | the quotes each options decision read (about 100 KB each) |

Each of these files goes once into `kept/`, beside the day folders, and every day's `manifest.json` names the ones that
belong with it. Nothing in `kept/` is ever written over: a file that changed after all is stored beside the first copy,
with part of its sha256 in its name, and one warning says so. The first copy, `kept/<path>`, stays for as long as any
stored day names that file, so a file damaged later never pushes out its good copy. When one of these files can't be
read or stored, that day's manifest names its last good copy, so the copy stays and a restored day has it. Nothing in
`kept/` is removed on such a night: the only good copy may be in the other place.

Two things are never copied:
- the keys file (`.env`), not even through a link to it: no link is followed;
- the market-data cache, which the code rebuilds from the provider.

## Where and when

- **When:** every day at 21:30, run by the launchd job `com.coinfliplab.backup`. Install it with
  `ops/install-backup.sh --yes`; `ops/uninstall.sh` removes it. If the Mac is asleep at 21:30, the job runs when the
  Mac next wakes.
- **On this disk:** `~/coinflip-lab-backups/<YYYY-MM-DD>/`.
- **Off the Mac:** the same folder in `~/Desktop/Claude/coinflip-lab/backups/<YYYY-MM-DD>/`, which iCloud syncs.
- **Retention:** each place keeps the newest 14 days and the newest 14 whole ones. A day is whole when every ledger and
  the archive were copied whole, so nights that failed push out no whole day, and at most 28 days are there. On a disk
  with less than 20 MB free only the newest whole day stays beside the newest 14. Only folders named like a date are
  ever removed, and files in `kept/` that no remaining day names any more. If a day's manifest can't be read, nothing in
  `kept/` is removed.
- **Twice on one day:** the second copy takes the place of the first, unless only the first is whole. Then the first one
  stays, and the warning says so.
- **Size:** on 2026-12-25 a day folder was 5.7 MB and `kept/` 11.5 MB. Stack 2's ledger grows by about 0.15 MB a
  session, so after a year the 14 day folders could take about 600 MB in each place, and `kept/` about 80 MB. Look
  again in the summer of 2027.
- **Each run** writes one line to `var/logs/backup.log`, and one more, marked `PRICES`, for the price check below.
- **Problems:**
  - A failed copy sends one Discord warning, "Backup failed". One file that can't be read costs itself alone:
    everything else is copied, and the warning names the file.
  - "Backup made, but look at this" is sent when the copy is whole but something is odd: a record that the copy before
    still had is gone from the lab, a file that should never change differs from its first copy, or an old copy can't be
    removed. The first two are said once. The last copy of a record that is gone goes after 14 whole nights, so restore
    it before then if it is needed. The first copy of a file that changed stays.
  - On a disk that is nearly full the ledgers come first; the files that never change wait for room, with a warning.
  - If the Desktop copy can't be written, a "Backup mirror failed" warning is sent, and the copy on this disk still
    stands.
- **By hand:** `.venv/bin/python -m qlab.backup` runs it now; add `--no-mirror` for this disk only.

## Checking that a copy can be restored

This rebuilds one day in a new folder and touches nothing in the lab. Every file is checked against its sha256, every
ledger as a database. Anything damaged is named, and so is anything that could not be copied that night:

```bash
.venv/bin/python -m qlab.backup --restore <day> --into ~/restored
```

To try the copy off the Mac, add `--dest ~/Desktop/Claude/coinflip-lab/backups`. It refuses a folder inside the lab and
one that holds something already. First tried on 2026-12-25 on a copy of the live records: all six ledgers and the 133
other files came back the same, and Stack 2's status, both books' totals included, read the same from the restored
folder as from the lab.

## Restoring a file

1. Stop the jobs, so nothing writes while you restore:
   ```bash
   ops/uninstall.sh
   ```
2. Pick a day. Check the copy:
   ```bash
   sqlite3 ~/coinflip-lab-backups/<day>/lab.db "PRAGMA integrity_check"
   ```
   It must print `ok`. `manifest.json` in the same folder has each file's sha256.
3. Keep the damaged file aside, then copy the good one in. Move the files SQLite left beside it aside too (`-journal`,
   `-wal`, `-shm`): after a crash in the middle of a write they still hold that write, and SQLite would play it into
   the good copy. The names map back as follows: `lab.db` to `var/lab.db`,
   `paper.db` to `var/paper.db`, `stockbot-state.db` to `var/stockbot/state.db`, `optionsbot-state.db` to
   `var/optionsbot/state.db`, `stockbot-paper.db` to `var/stockbot/paper.db`, `stackbot-state.db` to
   `var/stackbot/state.db`. Restore the stock bot's two files from the same day: the paper book's paper stages are
   numbered by the ledger's stage events, and the nightly parity check compares the two books. For everything else
   (Stack 2's `days/`, `inputs/`, `funds/` and `top200_live.csv`, the options bot's `inputs/`), rebuild the day in a new
   folder with the command above and move what you need from there. Stack 2's `cache/` is not copied: its next run
   fetches every session again.
   ```bash
   for f in var/lab.db var/lab.db-journal var/lab.db-wal var/lab.db-shm; do [ -e $f ] && mv $f $f.damaged; done
   cp ~/coinflip-lab-backups/<day>/lab.db var/lab.db
   ```
4. Start the jobs again:
   ```bash
   ops/install.sh --yes
   ops/install-backup.sh --yes
   ```
   Then check with `.venv/bin/python -m qlab.cli status`, `.venv/bin/python -m qlab.cli stockbot status`,
   `.venv/bin/python -m qlab.cli optionsbot status` and `.venv/bin/python -m qlab.cli stackbot status`.

Anything recorded after the copy was taken is not in it. Write down what the restore lost in `RESEARCH_LOG.md`. For
`lab.db`, this matters most: a trial that ran after the copy still counts. List it by hand from the research log, so
the count of tries stays honest.

## The price check that follows the copies

Added 2026-12-25 on the owner's yes. Every bot reads its fund prices from one unofficial source, Yahoo. When the copies
are done, the same nightly run compares the 21 funds' stored opens, closes and dividends of the last ten sessions with
Alpaca's (`qlab/data/price_check.py`).

- **It only raises a flag.** No bot reads from it, nothing is corrected, and the stored prices stay as they are. Of
  Alpaca's prices it keeps only the one beside a disagreement.
- **A disagreement** is a whole day at one source only, an open or a close more than 0.25% apart, or a dividend that is
  at one source only or of another size.
- **It is told once:** a Discord warning that night, and a line in the next daily message; again only when it changes
  (the other source lacks the day, or it grows past 5%). Three nights in a row without a comparison, of all the funds
  or of one that Alpaca refuses, are told too. When no night leaves a record at all, the daily message says so after
  four days (as long as that message is not switched on, nobody does).
- **What it never sees:** the sessions in the middle of an absence of more than ten sessions. It looks at the last ten.
- **It cannot hold up the backup.** It starts when the copies are done, in a process of its own that is ended after ten
  minutes, and the backup's result stands whatever comes of it. It is the only part of the run that uses the network
  and the stored Alpaca keys.
- **Its figures** are in `reports/ops/price-check.jsonl`, one line a night.
- **By hand, reading only:** `.venv/bin/python -m qlab.cli data price-check --since 2026-11-23`.

What it said on its first day about the bots' first 23 sessions (2026-11-23 to 12-24): 966 opens and closes, the widest
0.05% apart (XLY's close of 12-24, stored minutes after the bell; older days are within 0.01%), all 25 dividends the
same, no disagreement. In 2016 to 2021 the 0.25% level would have been passed on 2 to 28 days a year (XLF left out
before its spin-off of September 2016, which Yahoo takes out of its older prices and Alpaca does not).
