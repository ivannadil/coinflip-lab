# Backups

Added 2026-12-04 on the owner's yes ("Yes, add backups"). Until then no copy of the lab's records existed anywhere.
The 2026-12-04 research sprint found that.

## What is copied, and why

Three small files hold everything the lab cannot rebuild, a fourth once the options bot has run, and a fifth once the
stock bot has been promoted to its paper stage:

| File | What it holds |
|---|---|
| `var/lab.db` | every research trial, its verdict and every lockbox look. This is the count of tries that keeps the lab honest. |
| `var/paper.db` | the fund bots' paper book |
| `var/stockbot/state.db` | the stock bot's book, its decisions and its self-checks |
| `var/optionsbot/state.db` | the options bot's books, decisions and checks. Optional (added 2026-12-05): it exists from the bot's first run, and until then the manifest lists it as `missing` without failing the copy. A copy that exists and fails its check still fails it. |
| `var/stockbot/paper.db` | the stock bot's paper book (its orders, fills, positions, marks, parity checks and the Alpaca paper mirror's records), copied as `stockbot-paper.db`. Optional (added 2026-12-11) like the options bot's: it exists from the stock bot's first promotion to stage paper; until then the manifest lists it as `missing` without failing the copy, and a copy that exists and fails its check still fails it. |

Each one is copied with SQLite's online backup, which stays consistent even while the tick is writing. Then it is
checked with `PRAGMA integrity_check`. Alongside them, `extras.tar.gz` holds the small running output git does not
keep: `reports/daily`, `reports/ops`, `var/logs/notifications.jsonl`, `var/stockbot/top200_live.csv` and
`var/stockbot/cache/today` (the bars each decision read). `manifest.json` lists every file with its size and sha256,
the checks and the lab's git commit.

Two things are never copied:
- the keys file (`.env`);
- the market-data cache, which the code rebuilds from the provider.

## Where and when

- **When:** every day at 21:30, run by the launchd job `com.coinfliplab.backup`. Install it with
  `ops/install-backup.sh --yes`; `ops/uninstall.sh` removes it. If the Mac is asleep at 21:30, the job runs when the
  Mac next wakes.
- **On this disk:** `~/coinflip-lab-backups/<YYYY-MM-DD>/`.
- **Off the Mac:** the same folder in `~/Desktop/Claude/coinflip-lab/backups/<YYYY-MM-DD>/`, which iCloud syncs.
- **Retention:** each place keeps the newest 14 days. Only folders named like a date are ever removed.
- **Each run** writes one line to `var/logs/backup.log`.
- **Problems:**
  - A failed copy sends one Discord warning, "Backup failed".
  - If the Desktop copy can't be written, a "Backup mirror failed" warning is sent, and the copy on this disk still
    stands.
- **By hand:** `.venv/bin/python -m qlab.backup` runs it now; add `--no-mirror` for this disk only.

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
3. Keep the damaged file aside, then copy the good one in. The names map back as follows: `lab.db` to `var/lab.db`,
   `paper.db` to `var/paper.db`, `stockbot-state.db` to `var/stockbot/state.db`, `optionsbot-state.db` to
   `var/optionsbot/state.db`, `stockbot-paper.db` to `var/stockbot/paper.db`. Restore the stock bot's two files from
   the same day: the paper book's paper stages are numbered by the ledger's stage events, and the nightly parity check
   compares the two books.
   ```bash
   mv var/lab.db var/lab.db.damaged
   cp ~/coinflip-lab-backups/<day>/lab.db var/lab.db
   ```
4. Start the jobs again:
   ```bash
   ops/install.sh --yes
   ops/install-backup.sh --yes
   ```
   Then check with `.venv/bin/python -m qlab.cli status`, `.venv/bin/python -m qlab.cli stockbot status` and
   `.venv/bin/python -m qlab.cli optionsbot status`.

Anything recorded after the copy was taken is not in it. Write down what the restore lost in `RESEARCH_LOG.md`. For
`lab.db`, this matters most: a trial that ran after the copy still counts. List it by hand from the research log, so
the count of tries stays honest.
