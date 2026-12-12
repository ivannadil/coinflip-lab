# Stack 2's shadow bot ("the stack bot"): build specification

Written 2026-12-12 (Pacific) on branch `stack-2-s2bot`, cut from 72c2472, before any code. **Paper only, shadow
only**: nothing here places an order with any broker (Alpaca paper included), reaches a trading host, reads a key, or
sends a message.

Two people work from this document. A builder implements it. A blind tester writes tests from this document alone,
without seeing the builder's code. Where the build and this document disagree, the build is wrong. Where this
document and the card disagree, the card wins and the difference is reported; section 21 lists the ones found.

Sources, all read for this spec:
- the card, `research/hypotheses/H043-long-short-stock-stack.md` (23ce770), especially R2 to R10, "The shadow bot" and
  "Tombstone";
- `research/drafts/stack-2/BUILD-CONTRACT.md` (72c2472) and `APPROVED.md` (the owner's words);
- the lead's fixed design of 2026-12-12 (items 1 to 8 of the brief for this spec), written in below;
- the code at 72c2472: `qlab/live/tick.py`, `qlab/stockbot/{runner,feed,universe,clock,bot}.py`,
  `qlab/optionsbot/runner.py`, `qlab/data/{minute,store,stocks}.py`, `qlab/stocks/{panel,engine,costs}.py`,
  `qlab/backup.py`, `qlab/cli.py`;
- `docs/STOCK-BOT.md`, `docs/OPTIONS-BOT.md`, `OPERATIONS.md`, `prompts/evening-review.md`, the evening review's
  scheduled-task file (read only), and `research/drafts/d09-paper/SPEC.md` (the model for this document).

Words used here:
- **the book**: the pretend $10,000 account that holds the card's positions.
- **the control**: the pretend $10,000 coin-flip account beside it (section 9).
- **session t**: an XNYS session. **t+1** is the next session, **t-1** the one before.
- **the run of t**: the one run after the close of t (section 6).
- **held weights**: `H` (held over the day of t, set at the open of t) and `H-` (held over the night into t, which is
  the day weights of t-1). Signed fractions of the book's equity, as card R7.
- **target**: `T`, the netted sum of the sleeves' weights in force at an open (card R7), before the band, the cap,
  Rule 201 and the no-bar rule.
- **decision day**: a month's last session (the eight monthly sleeves decide) or a week's last session (N2 decides),
  or both.
- **live data**: the `LSData` that a run builds (section 7.4).
- **the money path**: anything that computes a return, a cost or an equity. **The position path**: decisions, choice
  sets, control draws and held weights.
- New York time throughout, unless Pacific is named. A full day closes at 16:00 and its run is due at 16:17. An
  early-close day closes at 13:00 and its run is due at 13:17.

---

## 0. The design in one screen

1. **A package of its own, started by the fund tick.** `qlab/stackbot/` runs as its own process, with its own lock
   and time budget. A new `STACK_BOT` hook in `qlab/live/tick.py`, right after `OPTIONS_BOT`, starts it when a run
   is due and returns at once. A failure is caught and logged and never reaches the fund bots, D09 or the options
   bot. There is no new launchd job and no new scheduled task. The config is `config/stackbot.yaml`. Moving it aside
   stops the bot.
2. **One run per session, after the close.** It is due at the close plus 17 minutes. The run does four things in
   order:
   - it stores the day's Alpaca data;
   - on a decision day, it runs the card's frozen rules on data up to the close, queues the next open's orders for
     both books, and stores the decision's inputs;
   - it books every session not yet booked, in order: yesterday's queued orders filled at the session's official
     open, both books marked to its official close, with R8's charges, dividends, splits and R9;
   - it runs its self-checks.

   No run starts from 100 minutes before an open to 17 minutes after the close, so the bot never works during
   market hours or next to any other bot's order window (section 6).
3. **The start.** The first run is after the close of Tuesday 2026-12-15. Monday stays D09's. That run computes the
   decisions in force (the month-end of 2026-11-30 and the week-end of 2026-12-11) and buys them at the open of
   2026-12-16, which is the card's first-session rule.
4. **Two books.**
   - The card book, and one coin-flip control: a spell-preserving twin drawn live with seed `[43, 3]`. A control
     spell ends when the real spell ends.
   - $10,000 each. Positions are weights of equity, shown as fractional shares. Costs follow card R8.
   - The arithmetic is the research engine's (`run_ls`), so the book is the backtest's arithmetic applied forward.
5. **Data from criterion (f)'s feeds only.**
   - Alpaca daily bars, and 15-minute bars (section 21, note N1), through D09's own feed functions and the fence of
     `qlab/data/minute.py`.
   - The lab's stored ^IRX file, and the stored fund files for the sector map.
   - Its own top-200 list and its own cache under `var/stackbot/`.
   - No new source.
6. **Self-checks, as D09's.**
   - Each decision replays identically from its stored inputs.
   - Each book reconciles, and equals the engine.
   - Restatements are explained.
   - Clean sessions are counted.
   - The counted run's kill levels and the twelve-month notice raise flags for a review. They never change a rule.
7. **Messages.**
   - The bot sends nothing.
   - `qlab stackbot status` prints its full state. `qlab stackbot status --line` prints exactly one line.
   - The evening review copies that line, word for word, into its note, and with it into the existing evening
     Discord message.
8. **Never:**
   - an order to any broker;
   - a change to D09, the options bot, the fund bots or any schedule;
   - a return computed for any session on or before 2026-11-27, the last day of the card's lockbox window.

---

## 1. Ground rules (each is tested in section 17)

- **R1 Paper and shadow only.**
  - The package has no order code. It imports nothing from `qlab.execution`.
  - Its only network path is `qlab.data.minute._get`, which reaches Alpaca's market-data host and refuses every
    trading path. It uses only the paths `/v2/stocks/bars` and `/v2/stocks/<TICKER>/bars`.
  - It never calls the corporate-actions endpoint. Corporate actions come from adjusted closes, as criterion (f)
    says.
- **R2 Nothing is sent.**
  - The package imports nothing from `qlab.notify`, and takes no notifier.
  - Failures are recorded in its own ledger and shown by `status` and `status --line`.
  - The tick hook's failure path logs one line to the tick's log and sends nothing (section 14.1).
- **R3 The others run byte-for-byte as before.**
  - Nothing under `qlab/stockbot/`, `qlab/optionsbot/`, `qlab/execution/` or `ops/` changes. Neither do
    `qlab/data/minute.py`, `config/stockbot.yaml`, `config/optionsbot.yaml`, `config/bots.yaml` or
    `config/system.yaml`.
  - In `qlab/live/tick.py`, only the hook block and its two call lines are added.
  - Section 3 lists every changed file.
  - D09's files are imported read-only (`feed.py`, `universe.py`), never edited.
- **R4 Frozen rules.**
  - The rules are `LSStockStack` with the card's params, read from the card's YAML header.
  - The card file's sha256 and a behaviour fingerprint are sealed in the config (section 8.5).
  - A difference means no new decision, an ERROR on the line, and bookkeeping that carries on.
  - Nothing changes a rule because of live results (the owner's words; card, "No changes from live results").
- **R5 No look at the card's windows.**
  - The money path never runs for a session on or before 2026-11-27. `book.NoLookError` is raised.
  - The money path never runs on stored research data.
  - Real-data tests and dry runs on stored data run the position path only (BUILD-CONTRACT, "Hard limits": no
    return, cost, twin or gate of H043 on real data before the counted run).
- **R6 Fail closed.**
  - A missing or stale input is an ERROR. No decision is made that day, and no session is booked from incomplete
    data.
  - A decision is never made after its deadline (section 6.2), and is never guessed.
  - Bookkeeping catches up later, from the official prices.
- **R7 Secrets never pass through anyone.**
  - The paper keys are read only by `minute._get`, as for D09.
  - No key appears in a log, the ledger, an exception or a status.
  - Tests use a fake `get` and a network tripwire.
- **R8 Data only from criterion (f)'s feeds**, with no new source (section 7.1).
- **R9 Writes only under `var/stackbot/`**, plus `var/logs/stackbot.log`.
  - Never `data/cache/` (read only), `var/stockbot/`, `var/optionsbot/`, `var/paper.db` or `var/lab.db` (read only,
    for the label).

---

## 2. Facts this design rests on

### 2.1 From the code at 72c2472

- **F1 The tick's hooks.**
  - `tick()` calls `_stock_bot` and then `_options_bot` after `_tick_locked` returns, inside the tick's own lock
    (`tick.py` 1002-1011).
  - Each hook returns at once when `rt.paths.sandbox` and its test double is None.
  - Each wraps its launch in `try`. On failure it logs and calls `_alert` (a Discord message, once a day).
  - `cmd_tick` prints only `now, session, market, ran, skipped, pending, failed`, and exits 1 only when `failed` is
    non-empty (`cli_live.py` 42-48). So a new key `out["stackbot"]` changes no printed output and no exit code.
  - When another tick holds the lock, `tick()` returns `busy` and calls no hook.
- **F2 The bot runners** (`qlab/stockbot/runner.py`, `qlab/optionsbot/runner.py`).
  - Each has its own `fcntl` lock file with the holder's pid, start time and uptime.
  - `SOFT_BUDGET` is 600 s, `HARD_BUDGET` 1,500 s (an alarm), `STALE_LOCK` 1,800 s of awake time, and
    `DIED_AFTER` 900 s.
  - `_spawn` starts `python -m qlab.cli <bot> tick` in a new session, with output to `var/logs/<bot>.log`.
  - A stuck run is killed only if `ps` shows it is that bot's `tick`.
- **F3 D09's feed** (`qlab/stockbot/feed.py`, frozen by the D09 paper SPEC, R2).
  - `FEED_DELAY` is 16 minutes: nothing newer than now minus 16 minutes is asked for. Alpaca's free plan serves SIP
    data once it is 15 minutes old.
  - `RESEARCH_END` is 2026-11-27. `OVERLAP_FROM` is 2026-11-13.
  - `multi_bars` asks for 100 tickers a request and falls back to one ticker at a time when a chunk fails.
  - `daily_rows_many` and `regular_session` read and trim the bars.
  - `BotCache(root)` writes daily rows (raw, `c_split`, `c_div`) and `c_all` re-downloaded in one go from the
    overlap, so that consecutive adjusted closes agree. It also writes 15-minute bars by year and a manifest of
    complete sessions.
  - `LiveSource(PanelSource)` gives `build_stock_panel` the research caches up to `RESEARCH_END` and the bot's cache
    after it.
  - `missing_history` is B032's list of 15-minute years that a returning stock lacks.
- **F4 The fence** (`qlab/data/minute.py`).
  - `_get` sends the paper keys (id starting `PK`) to `https://data.alpaca.markets` only, for listed paths only, and
    never follows a redirect.
  - It throttles to 170 calls a minute per process. The plan allows 200 for the whole key, which D09, the options
    bot and this bot share.
- **F5 The live top 200** (`qlab/stockbot/universe.py`).
  - `ensure_month(month, cache, path)` ranks a month that `top200.csv` lacks. It takes the top 200 members by median
    dollar volume over the 60 sessions before the month (at least 40 with a bar), from the research daily files and
    the given cache, and stores the result in the given csv.
  - `top200.csv` ends with 2026-11.
  - The member list (`components.csv`) ends 2026-08-18 (bank W003; the card names it as a limit).
- **F6 The panel builder** (`qlab/stocks/panel.py`).
  - It needs a 15-minute file for every planned year of every key, and the bars of all 21 funds for every calendar
    year in its span. Otherwise it raises `MissingStockData`.
  - `minute_plan` never plans a key beyond 2026, the research END's year.
  - A month's sector map uses the stored fund files' returns over the 120 sessions before the month.
  - `_aux` fills rf with zeros, silently, when the ^IRX file cannot be read (lines 1120-1126).
- **F7 The fund tick's data** (`qlab/data/store.py`, `config/system.yaml`).
  - With `refresh_on_tick: true`, PRE_OPEN (from 60 minutes before the open) and POST_CLOSE (from 10 minutes after
    the close) re-download the 21 funds, ^IRX and VIX from Yahoo.
  - USO and UUP are not among them. Their stored files were downloaded once, for H042.
  - `store._write` rewrites a file in place, which is not atomic.
- **F8 The evening review.**
  - It runs weekdays at about 13:25 Pacific (16:25 New York), from `prompts/evening-review.md` (steps 1 to 8).
  - Its scheduled task allows four read-only commands and caps the reply at 230 words.
- **F9 Kill levels.** `stats.bootstrap_max_drawdown(x, n_boot=2000, mean_block=10, seed=11, horizon=252)` gives
  `p50`, `p95` and `p99`. The stock runner stores it as `evidence.drawdown_1y` in `prelock.json` and writes
  `prelock_daily.csv` (column `net_excess`).
- **F10 Research statuses** (`var/lab.db`, table `hypotheses`): `CARD`, `REJECTED`, `PASSED_GATES_PENDING_FDR`,
  `PASSED_PRE_LOCKBOX`, `PASSED_LOCKBOX`.
- **F11 Backups** (`qlab/backup.py`): `OPTIONAL_LEDGERS` are copied with SQLite's online backup when they exist.
- **F12 Costs.** `StockCostModel.measured()` reads the full `half_spread_bps_stocks.json`. It takes the key's year or
  the nearest sampled year (the earlier on a tie), else half a cent over the open, with conventions 1.4's floor.
- **F13 D09's paper facts** (D09 paper SPEC 2.2, pages opened 2026-12-11).
  - Opening- and closing-auction orders cannot be fractional (A4).
  - Paper fills auction orders at the quote, not the auction price, per staff replies (A3).
  - The paper account's default balance is $100,000 (A6).
  - D09's Alpaca mirror is switched on in the owner's paper account (`config/stockbot.yaml`). It never shorts.

### 2.2 From the card and the contract

- **C1 Timing** (R3).
  - Monthly sleeves decide after the close of ME(m) and hold from the open of FS(m+1) to the open of FS(m+2).
  - N2 decides after the close of WE(w) and holds from the open of NX(w) to the open of NX(w+1).
  - Every trade is at an opening auction, and positions are held round the clock.
- **C2 Held weights** (R7): band 0.0002, cap, Rule 201, no-bar carry, in that order. A blocked change is not queued
  and is retried at the next open. **Costs** (R8): per side max(0.15 bp, s) + 0.35 bp; a 1% a year borrow fee and the
  bill charge, accrued in night segments over calendar days / 360; shorts pay dividends through total returns.
  **Stopped trading** (R9): five sessions without a bar end a holding at its last close, or at zero for a failure.
- **C3 The first session** (R2): every position in force is bought at the first open and pays its entry cost there;
  there is no night return.
- **C4 The shadow bot.** "A pretend $10,000 book, and beside it a coin-flip control book: one spell-preserving twin,
  as G3's, drawn live from the same choice sets with the fixed seed `[43, 3]`. A control spell ends when the real
  spell ends." It is labelled UNPROVEN unless the card passes every gate. The bootstrap's kill rules apply, and the
  owner is told if the book trails its control for twelve months running.
- **C5 The twin** (G3 section): draw order, eligibility over the whole spell with "the choice set at i0 only" as the
  fallback, no merging, kept cash months and weeks, sizing recomputed.
- **C6 The contract.**
  - `LSData` is a plain dataclass (`copy`, `truncate`), built by `build_ls_data(end)`.
  - `Decision` has `sleeve, decide, trade, until, choice, long, short, cash`.
  - `LSStockStack.decisions`, `betas`, `held_weights(data, decisions=None, start=None)`.
  - `run_ls(night_w, day_w, data, costs, start, end) -> LSResult`, and `LSCosts.scaled(k)`.
  - `ls_twins.spells` and `twin_decisions`.
  - "Nothing in the research build may assume it runs only on 2016-2021 data."

### 2.3 Not verified (no page opened; the design does not depend on them being true)

- **U1** Whether Alpaca's `1Day` bars include pre- and after-hours trades. If they do, a session's volume read at
  16:17 is a little lower than a later download's. The revision check measures this (7.7).
- **U2** Alpaca's rules for short sales in a paper account (easy-to-borrow names only, a margin account, no fractional
  shorts), and whether one login can hold several paper accounts. Section 20 depends on these and says so.
- **U3** How often the official closing print reaches the delayed feed after 16:01. A late print is caught the next
  evening as a revision (7.7, 10.6).

---

## 3. Files

New:
- `qlab/stackbot/__init__.py`, `config.py`, `clock.py`, `ledger.py`, `data.py`, `decide.py`, `control.py`, `book.py`,
  `checks.py`, `messages.py`, `fingerprint.py`, `bot.py`, `runner.py`, `cli.py`;
- `config/stackbot.yaml` (section 5);
- `docs/STACK-BOT.md`, an operator's page in the form of `docs/OPTIONS-BOT.md` that summarises sections 5 to 16;
- the builder's tests in `tests/test_stackbot_build.py`, the blind tester's in `tests/test_stackbot_spec.py`, and the
  real-data position parity in `tests/test_stackbot_parity.py` (section 17).

Changed, each with a test that every other path is unchanged:
- `qlab/live/tick.py`: `STACK_BOT`, `_stack_bot`, and one call after each `_options_bot(...)` call (14.1).
- `qlab/cli.py`: a guarded `stackbot` registration after the options bot's, with `_stackbot_unavailable` written like
  `_optionsbot_unavailable`.
- `prompts/evening-review.md`: the new step 7 and its references (section 15).
- `OPERATIONS.md`: a section "The stack bot (shadow, card H043)" (check, stop, resume, recover), and the evening
  review's row naming `Q stackbot status --line`.
- **Only with the lead's yes** (note N10): `qlab/backup.py` gains `OPTIONAL_LEDGERS["stackbot-state.db"] =
  "var/stackbot/state.db"` and the `EXTRAS` entry `var/stackbot/top200_live.csv`. `docs/BACKUPS.md` gains its row.

Needed from the research build (contract additions, note N4). If they are missing, the bot does the work itself, as
each item says:
- **A1** `build_ls_data(end, *, history_from="2016-01-04", source=None, funds=None, top=None)`. These are
  keyword-only and default to today's behaviour. `source` is passed to `build_stock_panel`. `funds` replaces the
  stored fund files' `adj_close` and `volume`. `top` replaces `top200.csv` in `month_ranks`. Without A1,
  `qlab/stackbot/data.py` assembles `LSData` from `build_stock_panel` exactly as `build_ls_data` does, and test C11
  proves the arrays identical on stored data.
- **A2** `LSStockStack` accepts data whose last session is a blank next session (7.4) and never reads its market
  fields. G0 implies this. Test D1 checks it.
- **A3** `LSResult` carries, per session, `night_net` and `day_net` (the two segments' net excess returns, with
  `daily_net = (1 + night_net)(1 + day_net) - 1`), `rfn`, `trading_cost` (a fraction of the equity at the open),
  `borrow_fee` and `bill_charge` (fractions of the equity at the previous close). Without A3, `book.py` computes the
  two segments itself from card R7 to R9, and the nightly engine identity (11.4) compares its daily net excess with
  `run_ls`'s.
- **A4** (optional) `LSStockStack.targets(data, decisions=None) -> D x K`: the netted target in force at each open.
  Without it, the queue is computed as 10.3 says.

Not touched: everything in rule R3, `qlab/stocks/` (read only), `data/` (read only), every existing test.

---

## 4. Public names the tester may import

- `qlab.stackbot.config`: `StackConfig`, `load(path=None) -> StackConfig | None` (None when the file is not in place),
  `problems(cfg) -> list[str]`.
- `qlab.stackbot.clock`:
  - `run_time(session)`, `decision_deadline(session)`, `may_start(now) -> str | None` (None when a run may start);
  - `is_month_end(session)`, `is_week_end(session)`, `deciding_sleeves(session) -> tuple[str, ...]`;
  - `next_session(session)`, `latest_due_session(now)`.
- `qlab.stackbot.data`: `as_of(data, t)`, `window(data, end, n=INPUT_SESSIONS, keep=None)`,
  `save_inputs(path, data) -> str`, `load_inputs(path)`, `lsdata_sha(data)`, `SyntheticProvider(full, fail=None)`,
  `DataReport`, `INPUT_SESSIONS`, `HISTORY_PAD`, `MISSING_LIMIT`, `SIGNAL_FUNDS`.
- `qlab.stackbot.decide`: `decide_at(strategy, data, t, sleeves)`.
- `qlab.stackbot.control`: `SEED`, `Spell`, `draw(...)`, `rng_state(rng)`, `rng_from(state)`.
- `qlab.stackbot.book`: `NO_BOOK_ON_OR_BEFORE`, `NoLookError`, `dollars(...)` (10.2), `fills(...)`.
- `qlab.stackbot.bot`: `StackBot`, `tick_hook`.
- `qlab.stackbot.messages`: `line(status, now) -> str`, `status_text(status) -> str`, `REASONS`.
- `qlab.stackbot.runner`: `launch`, `pending`, `run`, `holder`, `bot_lock`.
- `qlab.stackbot.ledger`: `Ledger` (section 12).
- `qlab.live.tick`: `STACK_BOT`, `_stack_bot`.

`StackBot(cfg, root, provider, *, costs=None, readonly=False, positions_only=False)`. With `positions_only=True` it
runs the position path only. That is the only way it may run on stored research data (rule R5), and the config's
start check is then skipped.

---

## 5. The config: `config/stackbot.yaml`

```yaml
# Stack 2's shadow bot: card H043 (research/hypotheses/H043-long-short-stock-stack.md), docs/STACK-BOT.md.
# PAPER ONLY, SHADOW: a pretend $10,000 book beside a pretend $10,000 coin-flip control book. No orders anywhere,
# nothing sent to Discord: its one daily line reaches the evening review through `qlab stackbot status --line`.
# Labelled UNPROVEN unless var/lab.db says H043 passed. Its rules are the card's, frozen; never changed for live
# results. Stop: mv config/stackbot.yaml config/stackbot.yaml.off (put it back to resume; missed decisions are never
# made late).
enabled: true
card: H043
card_path: research/hypotheses/H043-long-short-stock-stack.md
card_sha256: <sha256 of the card file at 23ce770, filled in by the builder>
strategy: ls_stock_stack          # params are read from the card's YAML header, never from this file
start: 2026-12-15                 # the earliest session the first run may be for; Monday 2026-12-14 stays D09's
capital: 10000.0                  # each book
control_seed: [43, 3]
fingerprint: <16 hex, printed by `qlab stackbot seal`, filled in by the builder in the merge commit>
```

Rules:
- The file is absent: the bot is stopped. `launch` starts nothing, and the line says "stopped" (13.1). The ledger and
  the cache stay as they are.
- `enabled: false` has the same effect.
- `start` must be 2026-11-30 or later (rule R5), or the config is refused.
- `problems(cfg)` returns `[]` when the config is sound. Otherwise it returns one reason for each check that fails:
  - the card file's sha256 differs from `card_sha256`;
  - the card's `strategy` is not `ls_stock_stack`;
  - `control_seed` is not `[43, 3]`;
  - `capital` is not 10000.0;
  - the behaviour fingerprint of the code differs from `fingerprint` (8.5).

  A problem means no decision, an ERROR on the line, and bookkeeping that carries on (R4).
- The bot never writes the file. A change to it is a reviewed commit.

---

## 6. The day

### 6.1 Timeline (New York; Pacific in brackets)

| Full day | Early close | What |
|---|---|---|
| 07:50 (04:50) | 07:50 | The last moment a stack run may start before the open (the open minus 100 minutes). With the 25-minute alarm, every run has ended by 08:15, before the fund bots' pre-open window at 08:30. It is also the **decision deadline** of the previous session (6.2) |
| 09:30 (06:30) | 09:30 | Open. Yesterday's queued orders "fill" at the official open. They are booked in the evening, from the daily bar's `o` |
| 16:00 (13:00) | 13:00 | Close |
| 16:10 (13:10) | 13:10 | The fund tick's POST_CLOSE refreshes the stored Yahoo files and ^IRX (F7) |
| 16:16 (13:16) | 13:16 | The delayed free feed covers the session through 16:00 |
| **16:17 (13:17)** | **13:17** | **The run of t is due.** The tick starts it within two minutes. It normally finishes in under four |
| 16:20 (13:20) | 13:20 | D09's CLOSE_BOOK and the options bot's CLOSE_BOOK, in their own processes |
| 16:25 (13:25) | 16:25 | The evening review reads `qlab stackbot status --line` |
| 16:40, 16:50 | 13:40, 13:50 | D09's REFRESH and CHECK; the options bot's CHECK |
| until 07:50 next session | | Retries and catch-up are allowed |

**Why 16:17.** The line must be ready before the evening review at 16:25.
- The free feed refuses SIP data less than 15 minutes old, and the lab asks for nothing newer than 16 minutes
  (`FEED_DELAY`).
- So 16:17 is the first moment at which the request window reaches 16:01: the 16:00 bar and the closing auctions'
  prints (Nasdaq's cross prints at 16:00:00; NYSE's normally within seconds).
- D09's CLOSE_BOOK reads the same daily bars at 16:20, with a four-minute margin. Starting three minutes earlier
  leaves about eight minutes for the run (normally under four) before the review. It also keeps the stack bot's
  panel build clear of D09's 16:20 phase, and well before D09's REFRESH (16:40) and CHECK (16:50).
- The cost of the smaller margin: a closing print later than 16:01 would be missing from the bar the bot books. The
  next evening's revision check sees the corrected bar (7.7), and the whole-life recomputation restates it (10.6).
- On an early-close day the run is due at 13:17, hours before the review.

### 6.2 When a run may start, and the decision deadline

- `may_start(now)` is None, so a run may start, unless `now` lies in the **forbidden interval** of a session S on its
  date: from `open(S) - 100 min`, inclusive, to `close(S) + 17 min`, exclusive. On a non-session day it is always
  None.
  - So, on a full day, runs start from 16:17 to 23:59 and from 00:00 to 07:49.
  - The bot never competes with the fund bots' windows, D09's decision or the options bot's.
  - It never downloads a half-finished bar.
- `run_time(t) = close(t) + 17 min`.
- `latest_due_session(now)` is the latest session whose run time is at or before `now`.
- `decision_deadline(t) = open(t+1) - 100 min`. A decision of t is made only by a run that starts before its
  deadline. Such a run may commit the decision a few minutes after the deadline: its alarm still stops it more than
  an hour before the next open. A decision that no such run makes is never made: it is **SKIPPED** if no run tried,
  and **FAILED** if a run tried and its inputs were missing.

### 6.3 What one run does, in order

A run starts with the latest due session `t`. Every step is idempotent: a step already done is skipped.

1. **Look.** Load the config. A missing file or `enabled: false` means stop, and the run records nothing. Then run
   `problems(cfg)` and read the label from `var/lab.db`, read-only (11.8).
2. **Data** (section 7). Download and store everything through `t`. On a month-end, rank t+1's month. Then write the
   data report of `t`, and say whether the book inputs and the decision inputs are complete (7.5).
3. **Live data.** Build `LSData` over `[history_from, t+1]`, with t+1 blank (7.4).
4. **Decide**, when `t` is a decision day, the run started before `decision_deadline(t)`, the decision inputs are
   complete and `problems(cfg)` is empty (section 8). Only `t` can still be decided: an earlier session's deadline
   always falls before `t`'s run time.
   - make the sleeves' decisions on the decision's window (8.2);
   - store the window as the decision's inputs, and the decisions;
   - make the control's draws, and store them with the generator's state;
   - replay the decision exactly, from the file (11.1).

   On the first run, make the decisions in force instead (6.5).
5. **Mark decisions that cannot be made.** For every earlier decision day whose decision was never committed: if its
   deadline has passed, record SKIPPED, or FAILED when a run tried with incomplete inputs. Its sleeves carry their
   previous decision (8.4).
6. **Book** every session from the first unbooked one to `t`, oldest first, for both books, when its book inputs are
   complete (section 10). Stop at the first session that cannot be booked.
7. **Queue.** Record the targets in force at t+1 against `H(t)` for both books (10.3).
8. **Check** (section 11):
   - the stored-data replay of the previous decision day;
   - the revisions;
   - the vendor check;
   - reconciliation and the engine identity of the sessions booked in this run;
   - the clean verdict of every session that has none yet;
   - the kill levels and the twelve-month notice.
9. **Prune** the stored inputs beyond the last 20 decision days (8.3).

The soft budget: no step starts after 600 seconds, and the next run continues from that step.

### 6.4 Catch-up, missed days, holidays, early closes, the year boundary

- **The Mac slept through the run.** The next run that may start does the bookkeeping of every missed session, from
  the official prices. A missed decision is made only if its deadline has not passed. Otherwise it is SKIPPED, its
  sleeves carry (8.4), and the session is not clean.
- **Holidays and weekends** have no session and no run. A week whose Friday is a holiday has its week-end on the
  Thursday; the calendar decides. Nights over weekends and holidays accrue their calendar days (10.2).
- **Early closes** move the run to 13:17 (for example 2026-12-24, N2's week-end that week).
- **The year boundary.** On 2026-12-31 the live data reaches t+1 = 2027-01-04, a year with no stored bars yet. The
  bot's panel source then supplies an empty year: all 21 funds and every planned key listed, with no bars, because
  no bar of a session that has not happened can be stored (7.4). Without this, `build_stock_panel` raises
  `MissingStockData` (F6). Note N5 says what this means for D09.

### 6.5 The first run

- The first run is for the first session `t >= start` that a run reaches before `decision_deadline(t)`. Live, that is
  2026-12-15, if the bot is merged by then (section 19). If that run cannot finish, the start moves to the next
  session. No session before the first run is ever booked.
- For each sleeve it finds the decision in force at t+1: the latest month-end at or before `t` for the monthly
  sleeves, and the latest week-end at or before `t` for N2. For a first run on 2026-12-15 these are 2026-11-30 and
  2026-12-11.
- Each decision is made on `window(as_of(live, d), INPUT_SESSIONS)`, from data up to its own close (8.2). It is
  stored with `first_run = 1`.
- The control draws for every spell at those decisions (9.3).
- Nothing is booked that evening. The line says what will be bought at the open of t+1 (13.1).
- The first trade session (2026-12-16) books every position in force at the open, pays its entry cost, and has no
  night (card R2, C3).

### 6.6 Retries and budgets

- A run that ends with incomplete inputs or an error records the cause on `t`'s session row. `pending` then starts
  another run at each tick for the first five attempts on that session, and every 20 minutes after that. Runs stop
  at the forbidden interval.
- `SOFT_BUDGET` 600 s, `HARD_BUDGET` 1,500 s, `STALE_LOCK` 1,800 s (awake time) and `DIED_AFTER` 900 s, as F2.

---

## 7. Data

### 7.1 Sources (criterion (f) and the lead's item 5)

| What | From | Read or written |
|---|---|---|
| Stock daily bars: raw, split-, dividend- and all-adjusted | Alpaca `1Day`, through `feed.daily_rows_many` and `minute._get` | written to `var/stackbot/cache/daily`, `daily_all` (`BotCache`) |
| Stock and fund 15-minute bars (the panel's rules, conventions 1.5 and 1.6; note N1) | Alpaca `15Min`, through `feed.multi_bars` | written to `var/stackbot/cache/bars15` |
| Corporate actions | derived from the adjusted closes, as the research engine derives them (`actions.derive` and the corrections table, via `LiveSource`) | nothing downloaded |
| The 15 signal funds (`SIGNAL_FUNDS`: SPY, IEF, HYG, GLD, USO, UUP, XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY): `adj_close` and `volume` | Alpaca `1Day`, adjustments `raw`, `split` and `all`, from 2016-01-04 to `t` in one go | written to `var/stackbot/funds/<SYMBOL>.csv.gz` |
| ^IRX | the lab's stored file, `data/cache/daily/_IRX.csv.gz`, and its manifest entry | read only |
| The sector map | the stored fund files of the nine sector funds, through `build_stock_panel` (F6) | read only |
| The top 200 | `top200.csv` (research months) plus the bot's own `var/stackbot/top200_live.csv` (months after), ranked by `universe.ensure_month` with the bot's cache | own csv written |
| Research history | `data/cache/stocks/{daily,daily_all,bars15}` and `data/cache/minute`, through `LiveSource` | read only |

No other source is used: no corporate-actions endpoint, news, quotes, SEC files or VIX. D09's live files under
`var/stockbot/` are never read.

### 7.2 The bot's own files

```
var/stackbot/
  state.db                  the ledger (section 12), SQLite in WAL mode
  cache/                    BotCache's layout: daily/, daily_all/, bars15/<NAME>/<YEAR>.csv.gz, bars<M>/, manifest.json
  funds/<SYMBOL>.csv.gz     t,o,h,l,c,v,c_split,v_split,c_all,v_all for the 15 signal funds, 2016-01-04 to the last stored session
  days/<YYYY-MM-DD>.csv.gz  each session's rows as the bot booked and decided on them (7.7)
  inputs/<YYYY-MM-DD>.npz   each decision's inputs (8.3); the last 20 decision days are kept
  top200_live.csv           its own monthly lists, for months top200.csv lacks
  lock, last_start.json, last_finish.json
var/logs/stackbot.log       one line per run
```

### 7.3 The data step

D09's REFRESH steps, run with D09's own functions on the bot's own folder:
- **Keys wanted for session t**:
  - every key on t's month list;
  - on a month-end, every key on t+1's month list (after ranking);
  - every key either book holds at `t` (night or day weight not zero);
  - every key in a decision of either book whose holding period covers t or t+1.
- **Keys grouped by `asof`.** The groups are made as D09's `AlpacaProvider._groups` makes them (from
  `stocks.spells()` and the daily manifest's `asof`). This is re-implemented in `data.py`; D09's class is not
  imported.
- **For each wanted key**:
  - daily rows, raw, `split`, `dividend` and `all`, from `OVERLAP_FROM` (2026-11-13), or from 2016-01-01 for a key
    with no research daily file, through `t`, capped at now minus `FEED_DELAY`, stored with `BotCache.store_daily`;
  - the 15-minute bars of every session after `RESEARCH_END` that the cache lacks, through `t`, stored by
    `regular_session` and `store_bars`.
- **The 21 funds of `panel.FUNDS`**: their 15-minute bars in the same way. The panel needs them for every year in its
  span.
- **The 15 signal funds**: daily rows `raw`, `split` and `all` from 2016-01-04 to `t` in one go, rewritten whole.
- **On a month-end** (in this order):
  - every other member of the member list on `t` gets raw daily rows only (no bars), as D09's REFRESH does;
  - then `universe.ensure_month(<t+1's month>, cache, var/stackbot/top200_live.csv)`;
  - then t+1's newcomers get the full download above;
  - then the B032 backfill. For each key and year that `feed.missing_history` lists and the bot's cache also lacks,
    one `multi_bars` request over that year, stored in the bot's cache. Never `stocks.download_bars15`, which writes
    the research cache.
- **The first run** ranks every month from `top200.csv`'s last month plus one through t+1's month, oldest first. For
  2026-12-15 that is 2026-12. To do so it downloads all members' raw rows from `OVERLAP_FROM`.
- `BotCache.note_session(t, keys, funds, complete)` records `t` as complete only when no request failed after
  retries.
- A run asks Alpaca for about 25 to 40 requests (100 tickers each, paged). D09's mid-afternoon REFRESH is the
  comparison.

### 7.4 The live data (`LSData`)

- **`history_from`** is the session `HISTORY_PAD` (320) sessions before the earliest decision computed by the first
  run: about 2025-08-20 for a first run on 2026-12-15. It is fixed at the first run and stored in `meta`. So every
  decision of the bot's life has at least 320 sessions of history, more than the deepest lookback of the card's rules
  (252 sessions plus one).
- **The span** is `[history_from, t+1]`. Its last session, t+1, is the **blank next session**:
  - its market fields are missing: O, H, L, C, V, night and day are NaN; split is 1, dividend and spin_value are 0;
    `has_bar` is False; the funds' values are NaN;
  - its U, rank and sector are those of t+1's month, which are known at t's close (card R2: the list of month m+1
    is fixed from the 60 sessions before FS(m+1); the sector map from data before the month);
  - rf is forward-filled, as `_aux` does.

  This lets the decision at `t` have `trade = t+1` inside the data, as the contract's `Decision` needs. The run
  asserts that every market field of t+1 is NaN or neutral. If one is not, the run records an ERROR and makes no
  decision.
- **Built by** `build_ls_data(end=t+1, history_from=history_from, source=StackSource(...), funds=<the 15 signal
  funds>, top=<research plus own months>)` (contract addition A1).
  - `StackSource(feed.LiveSource)` uses the bot's cache and its `top200_live.csv`, with no `session` (an after-close
    panel: nothing is masked).
  - It overrides only `year_bars(year, bar_minutes)`. For a year all of whose sessions are after `t`, it returns
    `{"days": that year's sessions, "keys": every key planned for that year, "funds": all 21 FUNDS}`, with every price
    bar NaN and every count 0 (6.4). Otherwise it returns `LiveSource`'s.
- **Funds.** `adj_close` is Alpaca's `all`-adjusted close. `volume` is the `v` of the same `all`-adjusted request,
  meant to put every session on one share basis. Whether Alpaca adjusts volume for splits is checked, not assumed:
  7.5 (j). Both cover the span.
- **rf** comes from the stored ^IRX file, as the research build reads it. The bot never relies on `_aux`'s silent zero
  (F6): it checks ^IRX itself first (7.5).
- **Keys**: every key with U = 1 on any session of the span, plus any key either book holds.
- `as_of(data, t)` returns sessions 0 to t+1 of `data`, with t+1 made blank as above. Applied to live data, which
  already ends at a blank t+1, it changes nothing. In tests it turns a complete history into what a run at `t` would
  see.
- `window(data, end, n)` returns the last `n` sessions up to `end`, inclusive. Its keys are those with U = 1 on any of
  its sessions, plus `keep`. Its `month_ranks` keep the months from three before `end`'s month through `end`'s month.
- When t+1 is itself a month's last session, the list of the month after it does not exist yet, so `month_ranks`
  simply lacks it. Nothing decided at `t` reads it (N3 at ME(m) reads the lists of m-2 and m+1).

### 7.5 Are the inputs complete?

**Book inputs of session s** (all needed to book s):
- (a) the cache holds `s` as complete;
- (b) at most `MISSING_LIMIT` (2%) of the keys wanted for `s` lack a daily bar on `s`;
- (c) ^IRX is current through s-1. That means the manifest entry for ^IRX was retrieved after the close of s-1, and
  the file's last row is no more than five calendar days before s-1 (bond-market holidays are forward-filled);
- (d) the live data was built without an exception.

A wanted key without a bar, within the 2%, is a halt by the card's rules (R7 step 4; R9), not a data error.

**Decision inputs of t** (all needed to decide), on top of the book inputs of `t`:
- (e) every one of the 15 signal funds has a daily bar on `t`;
- (f) on a month-end, the stored Yahoo files of the nine sector funds hold a row for `t`, because t+1's sector map
  reads it (F6). The file is read with up to three tries two seconds apart, because the fund tick may be rewriting it
  (F7). This is the only input that waits for the same evening's fund-tick refresh, normally done by 16:12;
- (g) on a month-end, t+1's month list exists with 200 keys;
- (h) the blank next session is blank;
- (i) `problems(cfg)` is empty;
- (j) on a week-end, the share-basis check of bank B001 on the Alpaca volumes of the nine sector funds. For each
  split inside the 27 weeks before `t` (found from Alpaca's raw against split-adjusted closes), the 26-week mean
  volume must not jump by about the split ratio at the split. It is the research build's own B001 check if builder A
  exposes it. If it fails, only N2's decision of `t` is FAILED, and N2 carries (8.4). The monthly sleeves are not
  affected.

### 7.6 Failure handling

| What failed | Booking | Decision | Line |
|---|---|---|---|
| Alpaca unreachable, or a chunk failed after retries | waits; retried (6.6) | waits until its deadline, then FAILED | ERROR, "not booked (...)" |
| More than 2% of wanted keys without a bar on t | waits | waits, then FAILED | ERROR |
| ^IRX not current | waits | waits, then FAILED | ERROR |
| A signal fund without t's bar | goes ahead | waits, then FAILED | ERROR on decision days only |
| Sector files without t on a month-end | goes ahead | waits, then FAILED | ERROR on month-ends |
| `MissingStockData` or `FundScaleError` from the panel | waits | waits, then FAILED | ERROR |
| `problems(cfg)` not empty | goes ahead | none until fixed | ERROR |
| The run died, hung or ran over budget | the next run continues | as above | ERROR if the session is still not booked |
| The ledger cannot be opened | nothing | nothing | ERROR, "its ledger could not be read" |

Every cause is a session-row reason and an incident (`incidents`, at most one per cause per session). The texts are in
Appendix B.

### 7.7 Revisions

- **The day file.** When session `s` is booked, `days/<s>.csv.gz` stores, for every key and fund the run used, `s`'s
  `o, h, l, c, v` and the derived `split, dividend, spin_value`. It also stores the funds' `c_all` and `v_all`.
- **The comparison.** The next run compares that file with the same session in its fresh download:
  - a different `o, h, l, c`, a different corporate action, or a bar that appears or disappears is a **revision**. It
    is an incident in the watch lane, listing the keys and fields. The session stays clean, as D09's revised bars
    (STOCK-BOT.md 6a);
  - a volume that differs, with the price fields unchanged, is counted only. The ledger keeps the median and the
    largest relative change of the day (U1).
- A revision that changes a booked number appears as a restatement (10.6), whose cause is then "data revised".

### 7.8 The vendor check

- **What it compares.** The Alpaca series of the 15 signal funds against the lab's stored Yahoo files:
  - the split-adjusted close (Alpaca `c_split`, Yahoo `close`), as a relative gap;
  - the daily total return (from Alpaca `c_all` and Yahoo `adj_close`), as an absolute gap.
- **Which days.**
  - The first run compares every overlapping day from 2016-01-04. For USO and UUP this is the whole comparison,
    because their Yahoo files are not refreshed (F7).
  - Every later run compares the last 252 overlapping days of the 13 funds the fund tick refreshes.
- **The verdict.** It is "ok" when at least 99% of overlapping days are within 50 bp on the close and within 10 bp on
  the return. Otherwise it is "differs", with the worst days.
- It is shown in `status`. A new "differs" is an incident. It never stops a decision and never makes a session not
  clean (note N2).

---

## 8. Decisions

### 8.1 Decision days

`deciding_sleeves(t)` returns the sleeves in card R6 order:
- `("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N3")` on a month-end only;
- `("N2",)` on a week-end only;
- all nine (`SP06 ... SE05, N1, N2, N3`) when both;
- `()` otherwise.

Month-ends and week-ends come from the XNYS calendar (card R1). Examples:
- 2026-11-30: the eight monthly sleeves;
- 2026-12-11, 2026-12-18 and 2026-12-24 (an early close): N2;
- 2026-12-31: all nine.

### 8.2 How a decision is made

- `decide_at(strategy, data, t, sleeves)`:
  - with `w = window(as_of(data, t), INPUT_SESSIONS)`, it calls `strategy.decisions(w)`;
  - for each sleeve in `sleeves` it returns the one `Decision` whose `decide` is `t`'s index in `w`;
  - none, or more than one, is an ERROR.
- `strategy = LSStockStack(**card_params)`, a new instance for each run.
- For each decision the ledger records the sleeve, `decide` and `trade` dates, `cash`, the choice set's keys, the
  long and short keys, each leg key's beta (`strategy.betas(w)` at the decision), and its R5 weight at gross 1
  (`+g_L/n_L` or `-g_S/n_S`).
- `INPUT_SESSIONS` is 300. The window ends at the blank t+1, so it reaches back to t-298, which covers the deepest
  lookback of the card's rules (t-252, for W(d) and SP06) with 46 sessions to spare. Test D1 (made-up data) and J3
  (stored 2021 data, positions only) prove that a decision on the window equals the decision on the full history. If
  they do not, raise the constant; it is not a rule.

### 8.3 Stored inputs

- `save_inputs(inputs/<t>.npz, w)` stores every field of the window `w`. The keys and sessions are stored as ISO
  strings, and `month_ranks` as JSON. It uses `numpy.savez_compressed`, which loses nothing.
- Its sha256, its first and last sessions and its key count go into the ledger table `inputs`.
- A window is about 300 sessions by about 260 keys, roughly 3 MB compressed.
- The last 20 decision days' files are kept and older ones deleted. Their ledger rows, with the sha256 and the replay
  results, stay for good.

### 8.4 When no decision is made

A decision that is SKIPPED (no run started before its deadline) or FAILED (a run tried, and the inputs were still
incomplete at the deadline) is not made late and is not replaced by cash.
- Its sleeves **carry**: the previous decision stays in force until the next decision that is made. In the
  `Decision` objects given to `held_weights`, the previous decision's `until` becomes the next made decision's
  `trade`.
- The control carries with the book, since no real spell changes.
- The session is not clean.
- The line says ERROR, with the reason.
- This is D09's convention ("Holdings are carried through each missed decision"). Note N6 asks the lead to confirm
  it.

### 8.5 Card, params and fingerprint

- The params are `cards.parse(card_path).meta["params"]`. The card file's sha256 must equal `card_sha256`.
- `fingerprint.behaviour_sha(params)` runs, on a fixed made-up `LSData`:
  - `LSStockStack.decisions` and `held_weights`;
  - the control's live draws (section 9);
  - `run_ls` with made-up costs.

  It hashes the rounded outputs (to 1e-9, with -0.0 turned into 0.0) and keeps the first 16 hex digits.
- The made-up data: 420 sessions on the real calendar from 2019-01-02; 120 keys in nine sectors; the 15 funds; a
  universe that changes monthly; quarterly dividends; one split; one key halted for 3 sessions; one key that stops
  trading (failed); a Rule 201 day. Made-up prices only repeat the check. They are not market evidence.
- `qlab stackbot seal` prints the fingerprint and the card's sha256 and writes nothing. The builder copies both into
  the config in the merge commit.
- A difference later means that code behind the rules changed. The bot makes no decision until a reviewed commit
  restores the code or, with the lead's and the owner's knowledge, records a new fingerprint. A changed rule is a new
  card (CLAUDE.md).

### 8.6 Exact replay right after the decision

This is check 11.1, run in the same run:
- load the npz, check its sha256, and run `decide_at` on it with a new strategy instance;
- replay the control's draws from the stored generator state.

Legs, cash flags and choice sets must be equal, and betas and weights equal to 1e-12. A difference is an ERROR and an
incident; the session is not clean. The decision stands as recorded.

---

## 9. The control book

### 9.1 What it is

One coin-flip twin of the whole stack, kept as the card's G3 twin, drawn live:
- it keeps each real spell's start, its length (the control spell ends when the real spell ends), its sleeve and its
  side;
- it keeps every leg's size (less any dropped spells), and N2's cash weeks and every sleeve's cash months;
- it holds a random stock from the same choice set instead of the real key.

Its sizing (R5, recomputed from its own keys' betas), shares, netting, band, cap, Rule 201, halts, stopped trading and
costs are the book's: the same `held_weights` and `run_ls` with the control's decisions.

### 9.2 Spells, live

At each real decision of sleeve s made at `t` (not skipped or failed), the bot compares each side's leg with s's
previous made decision:
- keys in both are **continuing** spells;
- keys only in the previous leg are **ended** spells;
- keys only in the new leg are **new** spells.

A real decision in cash ends every spell of that sleeve. A key that moves from long to short ends one spell and starts
another (card G3, item 1). On the first run every spell is new.

### 9.3 The draw

- Ended real spells end their control spells (the control key is released).
- New real spells are drawn in the card's order: by decision date; then by sleeve in R6 order; then by side, long
  before short; then by the real key, alphabetically.
- For each new spell, `eligible` is:
  - the sleeve's choice set at `t`, sorted by key;
  - minus every key the control's same sleeve holds, on either side, at s's previous decision or at `t` (continuing
    spells, and spells already drawn at `t`).

  The key drawn is `eligible[rng.integers(len(eligible))]`.
- The no-merge part equals the card's condition (i0-1 to i0+L). Every earlier spell started at or before i0 and is
  contiguous, so it is held at any decision from i0-1 on only if it is held at i0-1 or i0.
- **The generator** is one `numpy.random.default_rng([43, 3])` for the bot's life.
  - Its `bit_generator.state` is stored, as JSON, before and after each decision day's draws (table `control_rng`).
  - The next decision day restores it from the stored "after" state.
  - A run that restarts in the middle replays from the stored "before" state.
- **No eligible key**: the spell is dropped and counted. The control's leg has one stock fewer for that spell's life.
- **The control's `Decision`** for sleeve s at `t` has the real decision's `decide`, `trade`, `until`, `cash` and
  `choice`. Its `long` and `short` are the control keys of its active spells.

### 9.4 How it differs from G3's twin (stated in `docs/STACK-BOT.md` too)

- **Eligibility is checked only at the spell's start.** That is the card's fallback rule, the only one a live draw can
  apply, because the spell's length is not known yet. So a control key can leave the choice set during a spell, and
  is held until the real spell ends.
- **One generator over the bot's life**, where G3 uses one per twin over a whole history.
- The contract's `ls_twins.twin_decisions` draws spells from a whole decision history. Called each day, it would redraw
  past spells and read spell lengths that are not yet known. It is therefore not used live (note N3). If builder B
  exposes the spell definition (`ls_twins.spells`), `control.py` uses it for the continuing, ended and new split.

---

## 10. The books

### 10.1 Weights, not shares

- Each book holds signed weights of its equity, as the card's engine does: "The drift of true weights is ignored".
  Weights change only at opening auctions.
- At every segment boundary the engine re-applies the held weights to the equity at no cost. So the shares shown are
  indicative and are re-stated at every close as `weight x equity / official close`, as D09's shadow book does
  (D09 paper SPEC, F4).
- A fill's shares are `|change of weight| x equity at the open / official open`.
- Fractional shares throughout.

### 10.2 One session `s`, both books

The fractions come from `run_ls` (contract addition A3). The money path raises `NoLookError` for any `s` on or before
2026-11-27. With `E_prev` the booked equity at the close of s-1:

```
night_net   = sum_k H-_k x night[s,k]  -  L- x rfn  -  borrow          (card R7, R8; total-return nights)
              L- = sum of the positive H-, S- = sum of |negative H-|
              rfn = rf(s-1) x c(s) / 360,  borrow = 0.01 x c(s) / 360 x S-,  bill = rfn x S-  (accounting only)
E_open      = E_prev x (1 + night_net + rfn)                          (idle cash earns rfn; short proceeds earn nothing)
day_net     = sum_k H_k x day[s,k]  -  trading_cost                   (trading_cost = sum_k |H_k - H-_k| x rate_k)
E_close     = E_open x (1 + day_net)
daily_net   = (1 + night_net)(1 + day_net) - 1                        (must equal run_ls's daily net excess, 1e-12)
```

`c(s)` is the number of calendar days from s-1 to s: 1 on most nights, 3 over a weekend, 4 over a Monday holiday.

In dollars, as booked in `marks`:

| Item | Formula |
|---|---|
| positions, night | `E_prev x sum_k H-_k night[s,k]` |
| interest on idle cash | `E_prev x (1 - L-) x rfn` |
| borrow fee | `E_prev x borrow` |
| bill charge (not paid; the interest the short proceeds did not earn) | `E_prev x bill` |
| equity at the open | `E_prev + positions night + interest - borrow fee` |
| trading cost | `E_open x trading_cost` |
| positions, day | `E_open x sum_k H_k day[s,k]` |
| equity at the close | `E_open - trading cost + positions day` |
| long value, short value | `E_close x L`, `E_close x S` (from `H`) |
| idle cash, short proceeds, cash | `E_close x (1 - L)`, `E_close x S`, the sum |

Dividends and spin-offs are inside the total-return night (`night` divides by the ex-dividend base), so shorts pay
them (card R8, item 4). Splits are inside it too. The ledger records each ex-date of a held key (key, kind, amount per
share, the book's weight) as information for the status. It is never a separate cash flow.

### 10.3 Fills and the queue

- **Fills at the open of s.** For every key with `H_k != H-_k` the bot records:
  - `from_w`, `to_w`, the kind (`buy`, `sell`, `short`, `cover`, or `flip` when the sign changes);
  - the official open `O[s,k]` (the daily bar's `o`);
  - `value = |to_w - from_w| x E_open`, `shares = value / O[s,k]`;
  - `rate_bps`, and `cost = value x rate_bps / 1e4`.
- **Blocked changes** (information only). The bot compares the queue it recorded at s-1 with the fills at s. For each
  queued change that was not made, or not made in full, it records a `blocked` row with the first cause that applies:
  - `no_bar` (the key has no daily bar on s);
  - `stopped` (the key is in `stops`);
  - `rule201_A` or `rule201_B` (a new or larger short in a key restricted at s, by the card's tests read from the data);
  - `band_or_cap` otherwise.

  None is queued for later. The next open compares the held weight with the target then in force (card R7).
- **The queue at t.** For each book, the target in force at t+1 against `H(t)`. The target comes from
  `LSStockStack.targets` if it exists (A4). Otherwise the bot reads `H(t+1)` from `held_weights` on a copy of the live
  data in which t+1 has a bar for every key, with its open equal to t's close. That is "what the open would do if
  every stock opened at today's close". The queue is shown in `status` and decides nothing.
- **The rate.** `rate_bps = max(0.15, s_k,y) + 0.35`.
  - `s_k,y` is the key's `rest` half-spread for the trade's year in the full `half_spread_bps_stocks.json`, or for its
    nearest sampled year (the earlier on a tie). A trade in 2027 uses 2026's sample.
  - A key without any measured value uses `0.5 x 0.01 / O[s,k]`, half a cent over the open (card R8.1, R8.9; F12).
  - This is `LSCosts` built on `StockCostModel.measured()` with `open_rule="rest_like_close"`, never `scaled`.

### 10.4 The positions path, every run

- `held_weights(live, decisions, start=first_trade)` runs for each book, over the whole life, every run. The
  decisions are rebuilt from the ledger on the live data's indices, with `until` from 8.4.
- `run_ls(night_w, day_w, live, costs, start=first_trade, end=t)` then gives every session's fractions.
- So the book is the engine's path. Rule 201 (A) and (B), the no-bar carry, the band, the cap and R9 come from the
  research code, never from bot code.

### 10.5 Rule 201, halts and stopped trading, as they appear in the book

- **Rule 201.** Test (A) reads the low of s-1 against the close of s-2. Test (B) reads the open of s against the close
  of s-1. Both are known at the run of `s`. A blocked new or larger short is a `blocked` row and is placed at the first
  open without a restriction, if the target still asks for it.
- **No daily bar on s**: the weight is carried and there is no fill. The move across the gap counts in the first night
  after it (the engine's bridged night).
- **Stopped trading** (R9). A key with no bar on five sessions in a row has, in hindsight, ended at the close of its
  last bar day L. That is known only at the run of L+5. The bot books the effect that evening as a restatement (10.6):
  - the value at L's close, sold at that close's rate;
  - or zero for a failure (a long loses it; a short is covered at zero and gains it);
  - and the freed share in T-bills from then on.

  The ledger's `stops` table records the key, L, the kind and the session it was found.

### 10.6 Restatements

- Every run recomputes both books' whole paths (10.4). The money path covers only sessions after 2026-11-27.
- It compares every booked session before `t` with the recomputation: held weights to 1e-12, and the segment
  fractions to 1e-12.
- **All equal**: nothing happens.
- **Otherwise**: the first session that differs, s0, is found, and a `restatements` row records
  `booked E_close(t-1)`, `restated E_close(t-1)` (the recomputed fractions compounded from s0), the adjustment, and the
  cause:
  - `stopped trading` when a new `stops` row explains every difference;
  - `data revised` when a revision (7.7) on or after s0 explains it;
  - otherwise `unexplained`, which makes session `t` not clean (a bug until shown otherwise).
- The adjustment applies to `E_prev` before `t`'s night: `E_prev' = E_prev x (1 + adjustment)`. From then on the
  booked path equals the recomputed one.
- Booked rows are never edited (D09's B030: a booked phase is never downgraded). Today's change on the line includes
  the adjustment and says "restated" (13.1).

### 10.7 Worked example (made-up numbers; the tester's test F1 uses them)

The book holds, at the close of Tuesday s-1, `E_prev = $10,000.00` and, over the night into Wednesday s:
- AAA +0.15, BBB +0.10, CCC -0.20;
- so `L- = 0.25`, `S- = 0.20`, gross 45%.

^IRX at s-1 is 3.60, so `rf = 0.036`, `c = 1` and `rfn = 0.0001`.

| Night into s | |
|---|---|
| Night returns | AAA 100.00 to 101.00: +1.00%. BBB 50.00 to 49.75: -0.50%. CCC 80.00, dividend 0.40 ex s, opens 81.192: 81.192 / 79.60 - 1 = +2.00% |
| Positions | 10,000 x (0.15 x 0.01 + 0.10 x -0.005 - 0.20 x 0.02) = **-$30.000000** |
| Interest on idle cash | 10,000 x 0.75 x 0.0001 = **+$0.750000** |
| Borrow fee | 10,000 x 0.20 x 0.01 / 360 = **-$0.055556** |
| Bill charge (not paid) | 10,000 x 0.20 x 0.0001 = $0.200000 |
| `night_net` | -0.0030 - 0.25 x 0.0001 - 0.0000055556 = **-0.0030305556** |
| `E_open` | 10,000 x (1 - 0.0030305556 + 0.0001) = **$9,970.694444** |

At the open of s the targets in force are AAA +0.15, DDD +0.12, CCC -0.20 and EEE -0.05. No key is restricted, every
key has a bar, and the cap does not bind (gross 52%).

| Fill | Weight | Value | Open | Shares | Rate | Cost |
|---|---|---|---|---|---|---|
| BBB sell | +0.10 to 0 | $997.069444 | 49.75 | 20.041597 | rest 0.55 bp: 0.90 bp | $0.089736 |
| DDD buy | 0 to +0.12 | $1,196.483333 | 124.00 | 9.649059 | rest 0.75 bp: 1.10 bp | $0.131613 |
| EEE short | 0 to -0.05 | $498.534722 | 40.00 | 12.463368 | no measured value: half a cent over 40.00 = 1.25 bp, so 1.60 bp | $0.079766 |
| Total | traded 0.27 | | | | `trading_cost` = 0.0000302 | **$0.301115** |

| Day s | |
|---|---|
| Day returns | AAA 101.00 to 100.798: -0.20%. DDD 124.00 to 124.992: +0.80%. CCC 81.192 to 80.38008: -1.00%. EEE 40.00 to 40.20: +0.50% |
| Positions | 9,970.694444 x 0.00241 = **+$24.029374** |
| `day_net` | 0.00241 - 0.0000302 = **0.0023798** |
| `E_close` | 9,970.694444 - 0.301115 + 24.029374 = **$9,994.422703** |
| Today on the line | 9,994.422703 / 10,000 - 1 = -0.0557730%, printed `-0.06%` |
| `daily_net` (excess) | (1 - 0.0030305556)(1 + 0.0023798) - 1 = **-0.0006579677** |

At the close of s (indicative):

| Key | Weight | Value | Close | Shares |
|---|---|---|---|---|
| AAA | +0.15 | $1,499.163405 | 100.798 | 14.872948 |
| DDD | +0.12 | $1,199.330724 | 124.992 | 9.595260 |
| CCC | -0.20 | -$1,998.884541 | 80.38008 | -24.867909 |
| EEE | -0.05 | -$499.721135 | 40.20 | -12.430874 |

- Long value $2,698.494130. Short value $2,498.605676.
- Idle cash (earns T-bills) $7,295.928573. Short proceeds (earn nothing) $2,498.605676. Cash $9,794.534249.
- Check: cash + long - short = $9,994.422703, the equity.

DDD shows 9.649059 shares bought and 9.595260 held at the close, because the constant-weight convention re-states
the shares (10.1). The line for s reads "2 long / 2 short (gross 52%); today -0.06% ...".

Other nights:
- Friday to Monday: `c = 3`, `rfn = 0.036 x 3 / 360 = 0.0003`, and borrow is `0.01 x 3 / 360 x S-`.
- MLK day 2027: Friday 2027-01-15 to Tuesday 2027-01-19, `c = 4`.
- The first trade session has no night: `E_open` is $10,000.00 and every position in force pays its entry cost.

### 10.8 The control book

The control is booked with the same formulas, its own weights and its own equity from $10,000.00. It has its own
fills, marks, positions, restatements and stops.

---

## 11. Self-checks, clean sessions, kill levels, the notice, the label

### 11.1 Exact replay (each decision day, in the run that decides)

This is check 8.6. Its result is a `checks` row of kind `replay_exact`.

### 11.2 Stored-data replay (the next run after a decision day)

The run rebuilds `window(as_of(live, d), 300)` from the cache as it now stands, and compares it with `inputs/<d>.npz`
array by array:
- **Equal arrays**: the decisions must be equal too. If they are not, that is a bug: an ERROR, and session `d` is not
  clean.
- **Different arrays**: "revised after the decision", an incident, and the session stays clean. The decisions are
  re-run on the rebuilt window, and whether they changed is recorded. The book keeps the decision that was made.

The result is a `checks` row of kind `replay_stored`.

### 11.3 Reconciliation (each booked session, each book; to $0.005)

- `E_open = E_prev(adjusted) + positions night + interest - borrow fee`.
- `E_close = E_open - trading cost + positions day`.
- The fills' costs sum to the trading cost. The fills' values sum to `E_open x sum |H - H-|`.
- `cash + long value - short value = E_close`. The positions' values sum to long minus short.
- The positions' weights equal the held day weights (1e-12).

The result is a `checks` row of kind `reconcile`.

### 11.4 Engine identity (each booked session, each book)

`(1 + night_net)(1 + day_net) - 1` equals `run_ls`'s daily net excess to 1e-12 (kind `engine`). It holds by
construction with A3, and is the guard without it.

### 11.5 Clean sessions

Session `t` is **clean** when all of these hold:
- it was booked before the open of t+1;
- if it is a decision day, its decision was made, with complete inputs, by a run that started before its deadline
  (6.2);
- its `replay_exact` and `replay_stored` (if any), `reconcile` and `engine` checks passed;
- no `unexplained` restatement was booked on it;
- `problems(cfg)` was empty at its run.

Revisions, vendor differences, explained restatements and catch-up bookkeeping that finished before t+1's open keep
it clean.

The verdict is written once, when every check of `t` is done, and is never changed. The ledger counts clean sessions
in a row and in all.

### 11.6 Kill levels (flags for a review; never a suspension and never a rule change)

- **The levels.** The bot reads `research/reports/H043/prelock.json` and takes `evidence.drawdown_1y` (`p95` and
  `p99`). If that is absent, it computes the same thing from `prelock_daily.csv`'s `net_excess` with
  `stats.bootstrap_max_drawdown(x, horizon=252)` (F9). Either way it stores the levels in `meta` with the file's
  sha256, and reads them again only when the sha changes.
- **Before the counted run exists**: "kill levels: not set (no counted run yet)".
- **The measure**: the book's fall from its running peak of `prod(1 + daily_net)` since the first trade (net excess of
  cash, the series the bootstrap was measured on).
- **At or past `p95`**: WARNING, "past the counted run's 95% one-year level".
- **At or past `p99`**: WARNING, "past its 99% level". In both cases "a review is due".
- A level is said when it starts and is cleared when the fall is back under it.
- The bot keeps deciding and booking. MASTER-PROMPT's ladder (halve, suspend) does not apply: in shadow there is
  nothing to halve, and the owner wants the forward record kept (note N8).

### 11.7 The twelve-month notice

- At every month-end session that is booked, the bot records whether the book's equity is below the control's.
- When the last 12 month-end records are all "below", the notice is on: WARNING, "behind its control at 12 month-ends
  running; a review is due".
- It goes off at the first month-end with the book at or above the control.
- The earliest possible notice is at the 12th month-end after the start (2027-11-30).
- Note N9 gives the reading and the alternative.

### 11.8 The label

- The bot reads `var/lab.db` read-only (`sqlite3.connect("file:...?mode=ro", uri=True)`) for
  `SELECT status FROM hypotheses WHERE id = 'H043'`.
- `PASSED_PRE_LOCKBOX` gives `PASSED PRE-LOCKBOX`. `PASSED_LOCKBOX` gives `PASSED LOCKBOX`.
- Anything else gives `UNPROVEN`: `CARD`, `REJECTED`, `PASSED_GATES_PENDING_FDR`, no row, or a file that cannot be
  read.
- The label never changes what the bot does.

---

## 12. The ledger: `var/stackbot/state.db`

SQLite, WAL mode, one writer (the run). `status`, `pending` and `launch` open it read-only.

| Table | Key | Columns |
|---|---|---|
| `meta` | `key` | `value`: schema version, card, card sha, fingerprint, start, first run, first trade, `history_from`, capital, control seed, kill levels and their source sha, created at |
| `runs` | `id` | pid, started, finished, steps done, result, error |
| `sessions` | `session` | decision day (monthly, weekly), data status, book status (`DONE`, `PENDING`, `ERROR`), decide status (`NONE`, `DONE`, `SKIPPED`, `FAILED`), check status, clean (1, 0 or null), why not clean, attempts, last attempt, last error, booked at, decided at |
| `decisions` | `id`; unique (book, sleeve, decide) | book (`stack` or `control`), sleeve, decide, trade, cash, n_choice, choice (JSON), first_run, made at, inputs sha |
| `legs` | (decision, side, key) | beta, weight at gross 1, real key (control only) |
| `control_spells` | `id` | sleeve, side, real key, control key or null (dropped), start decide, end decide, eligible count |
| `control_rng` | `decide` | state before, state after (JSON) |
| `held` | (session, book, key) | night weight, day weight (non-zero only) |
| `fills` | (session, book, key) | ticker, from, to, kind, open, value, shares, rate bps, cost |
| `blocked` | (session, book, key) | why, target, held |
| `marks` | (session, book) | the items of 10.2, `rfn`, `night_net`, `day_net`, `daily_net`, total return, adjustment, n long, n short, gross |
| `positions` | (session, book, key) | ticker, weight, close, shares, value |
| `events` | (session, book, key, kind) | amount per share, weight (dividends, splits, spin-offs of held keys) |
| `queued` | (session, book, key) | held `H(t)`, target at t+1 |
| `restatements` | `id` | found, book, first session, booked equity, restated equity, adjustment, cause, detail |
| `stops` | (key, book, last bar) | kind (`stopped` or `failed`), found, weight |
| `inputs` | `decide` | path, sha256, first and last session, n keys, bytes, kept |
| `checks` | `id` | session, kind (`replay_exact`, `replay_stored`, `reconcile`, `engine`, `revision`, `vendor`), result (`ok`, `differs`, `error`), detail |
| `data_days` | `session` | keys wanted, keys with a bar, funds with a bar, ^IRX last row, sector files' last row, top month, downloaded at, day-file sha |
| `incidents` | `id`; unique (session, cause) | detail, at |
| `flags` | `name` | value, at (kill level, notice, stage `shadow`) |

`Ledger` methods the tester may use:
- `meta()`, `session(s)`, `sessions()`, `decisions(book)`, `spells(open_only=False)`, `marks(book)`, `held(book, s)`;
- `fills(s, book)`, `blocked(s, book)`, `positions(s, book)`, `queued(s, book)`;
- `restatements()`, `stops()`, `checks(s)`, `incidents()`, `clean_counts()`, `dump()`.

---

## 13. Status and the line

### 13.1 `qlab stackbot status --line`: exactly one line, ending with a period

It reads only: the config, the ledger, the lock and its run files, and `var/lab.db` (for the label). It writes
nothing and downloads nothing. It exits 0 even when the line reports an ERROR (the review reads the words), and 1
only when it cannot print a line at all.

**Prefix**: `Stack 2 [SHADOW, <LABEL>]`, with LABEL from 11.8.

**Numbers**:
- `HOLDS` = `<n_long> long / <n_short> short (gross <g>%)`, from the held day weights of the session (what is held
  into the next night). `g` is `round(100 x sum|H|)`.
- `TODAY` = `today <r>% (control <rc>%)`, each `E_close(s) / E_close(s-1) - 1` with two decimals and a sign. It
  includes any adjustment.
- `TOTAL` = `since start <R>% vs control <RC>% (since <first trade>)`, each `E_close(s) / 10,000 - 1` with one
  decimal and a sign.
- A value that rounds to zero prints `+0.00%` or `+0.0%`, never `-0.00%`.

**Cases**, the first that applies:

| Case | Line |
|---|---|
| The config is not in place, or `enabled: false` | `Stack 2 [SHADOW, <L>]: stopped (config/stackbot.yaml is not in place); last booked <d>: <TOTAL>.` The text after "stopped (...)" appears only if a session was ever booked. The disabled variant reads "(switched off in config/stackbot.yaml)" |
| No ledger, before the first run is due | `Stack 2 [SHADOW, <L>]: not started; its first run is after the close of <start>.` |
| The ledger cannot be opened | `Stack 2 [SHADOW, <L>]: ERROR: its ledger could not be read (var/stackbot/state.db).` |
| The first run is done and nothing is booked yet | `Stack 2 [SHADOW, <L>] <d>: holds nothing yet; at the open of <d+1> it buys <HOLDS of the queue>, its control <HOLDS of the control's queue>.` |
| The latest due session is booked | `Stack 2 [SHADOW, <L>] <d>: [ERROR: <reason>; ]<HOLDS>; <TODAY>; <TOTAL>[; rebalances at the open of <d+1>][; restated (see status)][; WARNING: <warning>].` |
| The latest due session is not booked; a run holds the lock | `Stack 2 [SHADOW, <L>] <d>: not booked yet (a run started at <HH:MM> New York is still going); last booked <b>: <HOLDS>; <TOTAL>.` |
| Not booked, no run, and now is less than 5 minutes after its run time | `... <d>: not booked yet (due at <HH:MM> New York); last booked <b>: <HOLDS>; <TOTAL>.` |
| Not booked otherwise | `... <d>: ERROR: <reason>; last booked <b>: <HOLDS>; <TOTAL>.` The reason is the session's last error, or "no run has started for <d> (due <HH:MM> New York)", or "a run started at <HH:MM> New York died before it finished" |

Rules for the booked case:
- `ERROR: <reason>` appears when the session is not clean (11.5): its decision was SKIPPED or FAILED, a check
  differed, a restatement was unexplained, or `problems(cfg)` was not empty. It also appears when an earlier session
  booked by the same run (a catch-up after a sleep) is not clean. The reason shown is that of the earliest such
  session, and every reason text names its session's date or deadline.
- `rebalances at the open of <d+1>` appears on a decision day whose queue changes any weight.
- `restated (see status)` appears when either book booked a restatement that session.
- `WARNING` appears for a kill level or the notice. If several apply, they are joined with " and ".
- `<d>` is the session the line is about. Times are New York, `HH:MM`.

Examples (made-up numbers):

```
Stack 2 [SHADOW, UNPROVEN]: not started; its first run is after the close of 2026-12-15.
Stack 2 [SHADOW, UNPROVEN] 2026-12-15: holds nothing yet; at the open of 2026-12-16 it buys 78 long / 74 short (gross 61%), its control 77 long / 74 short (gross 60%).
Stack 2 [SHADOW, UNPROVEN] 2026-12-17: 78 long / 74 short (gross 61%); today +0.12% (control -0.05%); since start +0.8% vs control +0.3% (since 2026-12-16).
Stack 2 [SHADOW, UNPROVEN] 2026-12-18: 79 long / 73 short (gross 62%); today -0.04% (control +0.02%); since start +0.8% vs control +0.3% (since 2026-12-16); rebalances at the open of 2026-12-21.
Stack 2 [SHADOW, UNPROVEN] 2026-12-31: ERROR: no decision (the stored sector-fund files end 2026-12-30; month-end decisions need 2026-12-31); 78 long / 74 short (gross 61%); today +0.01% (control +0.03%); since start +0.9% vs control +0.6% (since 2026-12-16).
Stack 2 [SHADOW, UNPROVEN] 2027-01-05: not booked yet (a run started at 16:17 New York is still going); last booked 2027-01-04: 81 long / 76 short (gross 63%); since start +1.1% vs control +0.4% (since 2026-12-16).
Stack 2 [SHADOW, UNPROVEN] 2027-03-02: ERROR: not booked (Alpaca had no daily bar for 9 of 214 stocks at 16:18 New York); last booked 2027-03-01: 80 long / 75 short (gross 60%); since start -2.3% vs control +0.4% (since 2026-12-16).
Stack 2 [SHADOW, UNPROVEN] 2027-06-11: 80 long / 75 short (gross 60%); today -0.21% (control +0.05%); since start -6.0% vs control +1.2% (since 2026-12-16); WARNING: 6.4% below its peak, past the counted run's 95% one-year level (5.9%); a review is due.
```

### 13.2 `qlab stackbot status`: the full state

It prints these lines, each starting with the prefix shown. The tester checks the prefixes and the facts named.

```
Stack 2 (card H043): PAPER, SHADOW, <LABEL> (research status <STATUS or "not readable"> in var/lab.db, read-only)
config: <path>, <enabled|switched off|not in place>; start <date>; card sha <ok|DIFFERS>; rules <unchanged since sealed (fingerprint ...)|CHANGED|not sealed>
first run: <date> (decisions of <d1> and <d2> in force); first trade <date>; history from <date>
last booked: <date> (finished <HH:MM:SS> New York)
book:    $<equity> (<since start>); today <r>%; <n> long / <n> short, gross <g>%; long $<x>, short $<y>; cash $<z> (idle $<a> earns T-bills; short proceeds $<b> earn nothing)
control: (the same fields)
costs since the first trade: book trading $<x>, borrow $<y>, bill charge $<z>; control ...
sleeves: one line per sleeve: <id> <last decision date> <n_long> long / <n_short> short | cash (<why>) | carried from <date> (<SKIPPED|FAILED> <date>)
next open (<date>): <no change | N keys change (buys a, sells b, shorts c, covers d, flips e); traded <x>% of the book>
self-checks: clean sessions <k> in a row (<m> of <n> since the first run); last exact replay <ok|DIFFERS> (<date>); last stored replay <...>; books reconcile <ok|DIFFERS>; engine <ok|DIFFERS>
data: <date>: <k> of <n> stocks with a bar; signal funds <f> of 15; ^IRX to <date>; lists to <month> (own copy from <month>); vendor check <ok|differs (...)>; revisions <n> (last <date>)
kill levels: <not set (no counted run yet) | drawdown <x>% (95% level <p95>%, 99% level <p99>%; from <file>)>
notice: below its control at <k> of the last 12 month-ends
restatements: <none | n (latest: <date> <book> <cause> <adjustment>)>
control draws: <n> spells open, <d> dropped since the start; generator state stored for <date>
last runs: up to 3 lines of started, finished, result
incidents: up to 5 latest, newest first
```

---

## 14. The tick hook and the runner

### 14.1 The hook (the only change to `qlab/live/tick.py`)

```python
STACK_BOT = None            # tests replace it with a callable (now) -> dict; None: qlab.stackbot's hook


def _stack_bot(rt: Runtime, now: pd.Timestamp, out: dict) -> None:
    """Stack 2's shadow bot (qlab/stackbot, docs/STACK-BOT.md), right after the options bot: when its run is due,
    start its own process (qlab.stackbot.runner: its own lock and time budget) and return at once. It sends nothing
    and writes nothing of the fund side's: a failure here is logged to the tick's log and kept in `out` only."""
    if rt.paths.sandbox and STACK_BOT is None:
        return                      # replays and tests of the fund tick never touch the stack bot's ledger
    try:
        if STACK_BOT is not None:
            res = STACK_BOT(now)
        else:
            from ..stackbot.runner import launch
            res = launch(now)
        out["stackbot"] = res
    except Exception as exc:  # noqa: BLE001 - the stack bot must never take the fund tick down
        rt.log.exception("stack bot failed")
        out["stackbot"] = {"error": f"{type(exc).__name__}: {str(exc)[:200]}"}
```

In `tick()`, `_stack_bot(rt, _as_ny(now), out)` follows `_options_bot(rt, _as_ny(now), out)` in the fixed-time branch,
and `_stack_bot(rt, _wall_clock(), out)` follows `_options_bot(rt, _wall_clock(), out)` in the live branch. Nothing
else in the file changes.

Unlike the two other hooks, the failure path does not call `_alert`. That keeps a stack-bot failure out of Discord, as
the owner asked ("not a new message stream"), and out of the fund side's `alerts` table. The failure still shows: the
session stays unbooked, so the line says ERROR (13.1).

### 14.2 `runner.launch(now, root=None, spawn=None) -> dict`

This is the options bot's launch, with the notifier removed and incidents written to the stack ledger.
1. The config is not in place, or not enabled: return `{"off": True}`.
   - The config's path comes from `qlab.config.ROOT` at call time, never from a constant set at import.
   - In this case nothing is created or opened: no `var/stackbot/` folder, no lock, no ledger.
   - So the existing fund-tick tests, whose `lab` fixture (`tests/live_fixtures.py`) points `QLAB_HOME` at a
     temporary folder without the config, see only `out["stackbot"] == {"off": True}`.
2. The lock is held:
   - if it was held for more than `STALE_LOCK` of awake time and `ps` shows `qlab.cli stackbot tick`, kill it, record
     the incident `runner:killed`, write `last_finish.json` with `killed`, and return `{"killed": pid}`;
   - otherwise return `{"busy": True, "age_seconds": ...}`.
3. If the last start is older than `DIED_AFTER` with no finish, record the incident `runner:died` (once a day) and
   write `last_finish.json` with `died`.
4. `pending(now)`, read-only. An empty list returns `{"idle": True}`. Otherwise spawn
   `python -m qlab.cli stackbot tick` (new session, output to `var/logs/stackbot.log`,
   `QLAB_HOME=<repo>`), write `last_start.json`, and return `{"started": pid, "due": [...]}`.

If the read-only look fails (a ledger mid-commit), it starts a run anyway, as the other launchers do.

`pending(now)`:
- returns `[]` when `may_start(now)` gives a reason, when the latest due session is before `start`, or when the
  retry backoff (6.6) applies;
- returns `[("first run", <t>)]` when there is no ledger and a first run is due;
- otherwise returns the due steps: for example `[("2026-12-17", "data"), ("2026-12-17", "decide"),
  ("2026-12-16", "book"), ("2026-12-17", "book"), ("2026-12-17", "check")]`, plus a `"skip"` step for a decision
  whose deadline passed with nothing recorded.

`launch` must return within one second when no download happens. It never runs the bot inside the tick.

### 14.3 `runner.run()` (`qlab stackbot tick`)

- The lock, `SIGALRM` at `HARD_BUDGET` (an `OverBudget` `BaseException`), then `bot.tick_hook(live_clock, deadline,
  root)`.
- Over budget, or an exception: an incident and a log line. Nothing is sent. `last_finish.json` is always written when
  the lock is free.

### 14.4 The log

One line per run in `var/logs/stackbot.log`: start, the steps done, the sessions booked, the decision (sleeves and
counts), the checks, and the time taken. No key and no webhook ever appears in it.

---

## 15. The evening review and its scheduled task (exact text)

### 15.1 `prompts/evening-review.md`

**Lines 7 and 8**: "(nor any `optionsbot` command but `optionsbot status`)" becomes:

```
(nor any `optionsbot` command but `optionsbot status`, nor any `stackbot` command but `stackbot status --line`)
```

**Step 2**: "do step 6 (the options bot), record one WARNING note covering both" becomes:

```
do steps 6 and 7 (the options bot and the stack bot), record one WARNING note covering all three
```

**A new step 7**, inserted after step 6. The old steps 7 and 8 become 8 and 9:

```
7. The stack bot: card H043, "Stack 2", a long-short stock stack that runs in SHADOW only, on paper, with no orders
   anywhere (its page is `docs/STACK-BOT.md`). Run `.venv/bin/python -m qlab.cli stackbot status --line`. It prints
   exactly one line. Put that line into the note word for word, as one sentence of its own: do not shorten, reword,
   round, translate or explain it, and say nothing else about the stack bot. If the command fails or prints nothing,
   write instead the one sentence "Stack 2: the status command failed." The stack bot's part sets the note's level
   only this way: a line that contains "ERROR" or "WARNING", or a failed command, makes the note at least WARNING;
   otherwise it leaves the level as the other steps set it. Its gain or loss, today or since the start, says nothing
   yet about the card: its rules are frozen and are never changed because of its results.
```

**The old step 7, now step 8**: "<four to nine plain sentences, one to four of them on the options bot>" becomes:

```
<five to ten plain sentences: one to four of them on the options bot, and one, the stack bot's line from step 7, word for word>
```

In the same step, "for the options bot, step 6 gives the level" becomes:

```
for the options bot, step 6 gives the level, and for the stack bot, step 7
```

**The old step 8 becomes step 9**, unchanged.

### 15.2 The scheduled task's `SKILL.md` (the lead applies this with the app's tool; this spec only writes the text)

In the paragraph that begins "Read /Users/ishanv/coinflip-lab/prompts/evening-review.md", the part "four read-only
commands run in /Users/ishanv/coinflip-lab (the lab's `status` and `monitor`, the options bot's `optionsbot status`,
and one search of the day's options-bot messages in the lab's notification log)" becomes:

```
five read-only commands run in /Users/ishanv/coinflip-lab (the lab's `status` and `monitor`, the options bot's `optionsbot status`, one search of the day's options-bot messages in the lab's notification log, and the stack bot's `stackbot status --line`)
```

The allowed-command limit line becomes:

```
- Do not run tick, data refresh, research, promotion, install or uninstall commands, any `optionsbot` command other than `optionsbot status`, or any `stackbot` command other than `stackbot status --line`, and do not touch launchd or any scheduled task.
```

The last sentence changes "Keep the reply under 230 words." to:

```
Keep the reply under 270 words.
```

---

## 16. Commands (`Q` = `.venv/bin/python -m qlab.cli`)

```
Q stackbot status                 # the full state (13.2); reads only
Q stackbot status --line          # one line (13.1); reads only; what the evening review copies
Q stackbot tick                   # one run of whatever is due (the fund tick starts it; 14.3)
Q stackbot run --dry-run [--as-of "YYYY-MM-DD HH:MM"] [--no-download] [--positions-only] [--ledger PATH]
Q stackbot seal                   # prints the behaviour fingerprint and the card's sha256; writes nothing
```

`run --dry-run`:
- It copies the ledger (or the given backup) and `var/stackbot/cache` to a temporary folder, removed afterwards. It
  sets the clock to `--as-of` (New York), runs everything due, and prints what it would record: sessions booked,
  decisions (each sleeve's leg counts or cash), the control's draws (counts), the queue, the checks and the line.
- `--no-download` uses the `StoredProvider`. That is the research caches, the copied bot cache and, for the 15 signal
  funds, the lab's stored Yahoo files (the research build's own inputs). It never touches the network.
- `--positions-only` runs the position path only. It is required, and enforced, for any `--as-of` on or before
  2026-11-27 (rule R5).
- Without `--dry-run`, `run` refuses. The only live run is `tick`.

---

## 17. Tests

All test modules have an autouse network tripwire: `socket.socket.connect` and `requests.Session.request` fail the
test. No test reads `.env`. Data are made up, except in `tests/test_stackbot_parity.py`, which reads the stored 2021
research data for the position path only and skips when the caches are absent.

**Fixtures the tester builds** from this document:
- `NY(text)`.
- A made-up `LSData` of at least 700 sessions from 2019-01-02 and 120 keys. It has nine sectors, the 15 funds, monthly
  lists whose membership changes, dividends, one split, a 3-session halt, a key that stops trading (one variant fails,
  one does not), and a Rule 201 day. Enough for every sleeve to be live.
- `SyntheticProvider(full, fail=...)`, which serves `as_of(full, t)` and can fail a step.
- A `FakeGet(path, params)` that records paths.
- A fake `spawn`. A fake `ps`.

### A. Wiring and isolation

- **A1** In a sandbox with `STOCK_BOT`, `OPTIONS_BOT` and `STACK_BOT` set to recorders,
  `tick(now=NY("2026-12-16 16:18"), paths=sandbox)` calls each once, in the order stock, options, stack, with the
  same `now`. `out["stackbot"]` is the stack recorder's return.
- **A2** `STACK_BOT` raises `RuntimeError("boom")`:
  - the tick returns, and `out["stackbot"] == {"error": "RuntimeError: boom"}`;
  - `out["failed"]` equals that of a run without the hook;
  - the fake notifier got nothing;
  - the sandbox's state has no alert row about the stack bot;
  - `cmd_tick`'s exit code is unchanged.
- **A3** Two labs (the `lab` fixture of `tests/live_fixtures.py`, with the same bots, cache and fixed tick times
  across a whole session). One has `STACK_BOT` returning `{"idle": True}`; the other has `tick._stack_bot` patched to
  `lambda rt, now, out: None`. These must be identical:
  - `paper.db`'s dump;
  - `notifications.jsonl`;
  - `reports/daily`;
  - `out` without `"stackbot"`;
  - the stock and options recorders' calls.
- **A4** A sandbox with `STACK_BOT = None` never calls `qlab.stackbot.runner.launch` (patched to raise).
- **A5** `launch(now, root=tmp, spawn=fake)` returns `{"started": pid, "due": [...]}` within one second, and writes
  only `last_start.json`.
- **A6** An AST and text scan of `qlab/stackbot/*.py` finds:
  - no import of `qlab.notify`, `qlab.execution` or `requests`;
  - none of the strings `paper-api`, `/v2/orders`, `/v2/positions`, `/v2/account` or `/v1/corporate-actions`;
  - only `qlab.data.minute._get` as a network path (directly or through `qlab.stockbot.feed`).
- **A7** A full made-up run, with `QLAB_HOME` at a temporary copy whose `data/cache` is read-only, writes only under
  `var/stackbot/` and `var/logs/stackbot.log`. The research caches' sha256s are unchanged.
- **A8** A `qlab.stackbot` that fails to import leaves `qlab status` and `qlab optionsbot status` working, and prints
  "qlab stackbot is unavailable (...)".
- **A9** With the `lab` fixture and no `config/stackbot.yaml`, `lab.tick("2026-12-16 16:30", settings)` gives
  `out["stackbot"] == {"off": True}`, and `var/stackbot/` does not exist afterwards.

### B. Clock

- **B1** `run_time`: `2026-12-16` gives 16:17 New York (-05:00), and `2026-12-24` gives 13:17.
- **B2** `may_start`:
  - on 2026-12-16 it is None at 07:49, a reason at 07:50, 12:00 and 16:16, and None at 16:17;
  - it is None on Saturday 2026-12-19 at 10:00 and on Friday 2026-12-25 at noon.
- **B3** `decision_deadline`:
  - 2026-12-18 gives 2026-12-21 07:50;
  - 2026-12-24 gives 2026-12-28 07:50;
  - 2026-12-31 gives 2027-01-04 07:50;
  - 2027-01-15 gives 2027-01-19 07:50.
- **B4** `deciding_sleeves`:
  - 2026-11-30 gives the eight monthly sleeves in R6 order;
  - 2026-12-11 gives `("N2",)`, and so does 2026-12-24;
  - 2026-12-31 gives all nine in R6 order;
  - 2026-12-16 gives `()`;
  - 2027-03-25 (the Thursday before Good Friday) gives `("N2",)`.
- **B5** `run_time("2027-03-15")` is 16:17 at -04:00.
- **B6** `latest_due_session`:
  - at `NY("2026-12-16 16:16")` it is 2026-12-15, and at 16:17 it is 2026-12-16;
  - on `NY("2026-12-19 12:00")` it is 2026-12-18.

### C. Data (made-up)

- **C1** Of 150 wanted keys, 3 without a bar on t: booked, with those keys carried (`blocked` rows `no_bar`). With 4
  missing: not booked. The line is `ERROR: not booked (Alpaca had no daily bar for 4 of 150 stocks at ...)`.
- **C2** A signal fund without t's bar on a decision day: no decision, then FAILED at the deadline. On a non-decision
  day: booked normally.
- **C3** ^IRX's manifest retrieved before the close of t-1: not booked, with the reason of Appendix B.
- **C4** On a month-end with the sector files ending at t-1: booking DONE; the decision waits and is FAILED at the
  deadline; the sleeves carry.
- **C5** `as_of(full, t)`:
  - t+1's market fields are blank and its U, rank and sector equal `full`'s;
  - a live data whose t+1 has a finite `C` is refused with an ERROR.
- **C6** `StackSource.year_bars(2027, 30)` with `t = 2026-12-31` lists all 21 funds with no bars. A made-up panel to
  2027-01-04 builds without `MissingStockData`.
- **C7** Revisions:
  - a day file against a re-download with one changed close gives a `revision` check `differs` and an incident, and
    the session stays clean;
  - a volume-only change gives no incident and a recorded volume statistic.
- **C8** The vendor check flags one day off by 1% and names it. The clean count is not affected.
- **C9** `FakeGet` sees only `/v2/stocks/bars` and `/v2/stocks/<TICKER>/bars`. Every request's `end` is at most now
  minus 16 minutes.
- **C10** Members' raw rows and the ranking happen only on month-ends and at the first run. The list is written to
  `var/stackbot/top200_live.csv`, never to `var/stockbot/`.
- **C11** (if A1 is missing) The bot's own `LSData` assembly equals `build_ls_data`'s arrays on made-up sources.

### D. Decisions

- **D1** On the made-up data, for every decision session d after the first 320 sessions,
  `decide_at(strategy, as_of(full, d), d, deciding_sleeves(d))` equals `LSStockStack.decisions(full)` at d: legs,
  cash and choice. The window's last session is blank (A2).
- **D2** A first run on a mid-month Tuesday:
  - stores the last month-end's and the last week-end's decisions with `first_run = 1`;
  - the control drew for every spell;
  - nothing is booked;
  - the queue covers the targets at t+1.
- **D3** A first run on a session that is both a month-end and a week-end makes all nine of that day's decisions.
- **D4** No run until after the deadline: SKIPPED, the previous decision carried (its `until` extended in what
  `held_weights` receives), and the session not clean. The line shows `ERROR: no decision: missed (...)`.
- **D5** Inputs missing until the deadline: FAILED, carried, not clean.
- **D6** Stored inputs:
  - the npz's sha256 equals the ledger's, and the exact replay is `ok`;
  - changing one stored value gives `differs`, and the session is not clean;
  - a strategy patched to be non-deterministic gives `differs`.
- **D7** A changed card sha, a params mismatch or a changed fingerprint: no decision, the Appendix B reason, and
  bookkeeping continues.
- **D8** After 25 decision days, only the last 20 npz files exist. All 25 `inputs` rows remain.
- **D9** The same run twice gives the same `Ledger.dump()`.

### E. Control (made-up)

- **E1** The tester writes a reference draw from section 9.3: card order, `default_rng([43, 3])`, eligibility at the
  start, no merge. On a scripted sequence of real decisions, the bot's control keys equal it.
- **E2** Every drawn key is in the choice set at its start, and is not held by the control's same sleeve at the
  previous decision or at the start.
- **E3** A control spell ends exactly when its real spell ends. A control key that left the choice set mid-spell is
  kept.
- **E4** With no eligible key the spell is dropped and counted, and the control leg is smaller by one.
- **E5** Cash weeks and cash months are copied from the real stack.
- **E6** A run stopped after storing the "before" state and restarted gives the same draws as one uninterrupted run.
- **E7** The control's held weights equal `held_weights(full, control_decisions, start)`.

### F. Books (made-up)

- **F1** The worked example (10.7). `dollars(...)` gives every figure to $0.000001, and every fraction to 1e-10.
  `run_ls` on a 2-session made-up `LSData` with those returns, opens and the given rates gives the same `night_net`,
  `day_net` and `trading_cost` (with A3).
- **F2** The first trade session: no night, entry costs on every position, `E_open = 10,000`.
- **F3** Friday to Monday: `c = 3`. Friday 2027-01-15 to Tuesday 2027-01-19: `c = 4`.
- **F4** Rule 201:
  - (A) a low 10% under the previous close blocks a new short and a larger short at the next open (`blocked`
    `rule201_A`), and allows a cover;
  - (B) a night of -10% or worse blocks the same at that open;
  - the short is placed at the first open without a restriction.
- **F5** No daily bar on s: no fill, the weight carried, and the gap counted in the next night.
- **F6** A key held long, without bars for five sessions:
  - on the fifth, a restatement with cause `stopped trading`, valued at its last close;
  - the variant that fell more than half has its value lost; held short, it gains the value;
  - after the restatement the equity equals `run_ls`'s path to $0.005.
- **F7** A split and a dividend on the same ex-date for a short: inside the night, matching `run_ls`. The `events` row
  is recorded.
- **F8** 11.3's identities hold on every session of a 60-session run.
- **F9** 11.4 holds on every session.
- **F10** `dollars(...)` or a booking for a session on or before 2026-11-27 raises `NoLookError`. A config with
  `start: 2026-11-27` is refused.
- **F11** Costs:
  - a key without a measured value pays half a cent over the open plus 0.35 bp, with the 0.15 bp floor;
  - a 2027 trade takes the 2026 sample;
  - equal distance takes the earlier year.

### G. Checks, counts, levels, label

- **G1** One case for each condition of 11.5, and its verdict.
- **G2** Kill levels:
  - a fake `prelock.json` with `drawdown_1y {p95: 0.05, p99: 0.08}`, and separately a fake `prelock_daily.csv` (with
    the expected levels computed by `bootstrap_max_drawdown` in the test);
  - the WARNING texts start at the levels and clear below them;
  - the bot keeps deciding after a level.
- **G3** Twelve month-ends below the control turn the notice on. One at or above turns it off.
- **G4** The label:
  - each research status of 11.8 maps as stated;
  - `var/lab.db`'s sha256 is unchanged after `status`;
  - a missing `lab.db` gives UNPROVEN.

### H. Status and line

- **H1** to **H9**: one test per case of 13.1, each with its exact text, using the example numbers. This includes
  `rebalances`, `restated` and two warnings joined with " and ".
- **H10** `-0.004%` prints `+0.00%`; `-0.04%` in the total prints `+0.0%`.
- **H11** `status --line` and `status` leave every file's sha256 unchanged and make no request.
- **H12** `status` has every prefix of 13.2.

### I. Runner

- **I1** A second run finds the lock and returns `{"busy": True}`.
- **I2** A lock held for 31 minutes of awake time, with the fake `ps` showing `qlab.cli stackbot tick`, is killed and an
  incident is recorded. With another command, it is left alone.
- **I3** A start without a finish after 15 minutes gives one incident a day, and the line's ERROR "died".
- **I4** A hook that outlives a scaled-down hard budget is stopped. Steps after the soft budget wait for the next run.
- **I5** Retry backoff: five attempts at successive ticks, then one every 20 minutes.
- **I6** `pending` returns `[]` inside the forbidden interval.

### J. Real data, positions only (`tests/test_stackbot_parity.py`)

`full = build_ls_data("2021-12-31")`. The bot is `StackBot(..., positions_only=True)` with a `SyntheticProvider(full)`,
and its first run is 2021-03-16. It runs every session to 2021-12-30.
- **J1** Every stored decision equals `LSStockStack(**card_params).decisions(full)` at its session.
- **J2** The bot's held weights each day equal `held_weights(full, None, start=<index of 2021-03-17>)` for the same
  days, to 1e-12. The exception is any key inside an R9 window, from the day after its last bar to the day the stop
  became known; those windows are listed.
- **J3** For every 2021 decision session, `decide_at` on the window equals the decision on `full`.
- **J4** The time of one decision-day run is reported. It must be under 60 seconds.
- **J5** `book.dollars` and `run_ls` are patched to raise, and never ran. Nothing about returns is printed or
  asserted.

### K. Prompt

- **K1** `prompts/evening-review.md` contains the new step 7 exactly as 15.1, the renumbered steps 8 and 9, and the
  changed lines 7 and 8, step 2 and the step-8 placeholder.

### L. The rest

- **L1** Every existing test passes unchanged. `git diff --stat <base> -- tests/` lists only the three new files.
- **L2** `qlab bank check` passes.

---

## 18. Acceptance, before merge

Run everything from the build's worktree with `/Users/ishanv/coinflip-lab/.venv/bin/python`.

1. The full suite passes, including sections A to L. Report the counts collected, passed, skipped and new. `qlab
   bank check` passes.
2. This diff is empty:
   `git diff <base> -- qlab/stockbot qlab/optionsbot qlab/execution qlab/data/minute.py config/stockbot.yaml
   config/optionsbot.yaml config/bots.yaml config/system.yaml ops`.
   The diff of `qlab/live/tick.py` is the block of 14.1 and two call lines. The diff of `qlab/cli.py` is the stackbot
   registration (plus, if the research build shares the branch, its own allowed lines). The diff of
   `prompts/evening-review.md` is section 15.1.
3. `Q stackbot seal` prints the fingerprint and the card's sha256 recorded in `config/stackbot.yaml`.
4. Test J passes, with its timing.
5. A dry run on stored 2021 data, positions only, as a first run: `Q stackbot run --dry-run --as-of "2021-06-30
   16:30" --no-download --positions-only`. 2021-06-30 is a month-end but not a week-end, so it prints the decisions in
   force: the eight monthly sleeves' of 2021-06-30 and N2's of 2021-06-25. They equal `LSStockStack.decisions(full)`
   at those sessions, as in J. It prints no return.
6. A timing run of a whole bot day on made-up data of real size: 330 sessions, 300 keys, a decision day with every
   sleeve. It takes under 4 minutes with no downloads, and its peak memory is reported.
7. `docs/STACK-BOT.md`, `OPERATIONS.md` and (with the lead's yes) `qlab/backup.py` and `docs/BACKUPS.md` are
   updated.
8. An independent review reads the diff against this spec, as the lab did for the stock bot and the options bot.
9. The lead applies 15.2 to the scheduled task with the app's tool, and checks it by reading the task back.

No acceptance step uses the network, reads `.env`, runs a bot command against the live folder, or books a session.
The first real run is the first live test. The lead watches its line on 2026-12-15 and checks `Q stackbot status`
after it.

---

## 19. The merge rule

- **Never between 12:20 and 14:00 Pacific on a trading day.** That is 15:20 to 17:00 New York: the fund bots' closing
  window, D09's decision and close, the options bot's, the evening review, and D09's REFRESH and CHECK.
- **Only when no bot run is going.** Immediately before the merge, check that none of `var/tick.lock`,
  `var/stockbot/lock`, `var/optionsbot/lock` and `var/stackbot/lock` is held. Use `runner.holder()` for the three bot
  locks, and a non-blocking `flock` test on the tick lock.
  - The tick runs the working tree every two minutes, so the merge is one fast-forward done right after a check.
  - If a lock is held, wait and check again.
- **Not on Monday 2026-12-14 before 14:00 Pacific**, D09's first paper day ("nothing that needs me 12:40 to 1:55 pm
  Monday"; the merge needs nothing of the owner's, but the day stays D09's).
- **Preferred window**: Monday 2026-12-14 between 14:30 and 20:00 Pacific, after D09's CHECK of that day is DONE.
  **Fallback**: Tuesday 2026-12-15 between 06:45 and 12:00 Pacific, outside the fund bots' pre-open window (05:30 to
  06:18 Pacific).
  - Both are before the first run is due (2026-12-15, 13:17 Pacific).
  - If the merge slips past 12:20 Pacific on the 15th, merge after 14:00 Pacific. The first run for 12-15 then
    happens at the next tick, before its 04:50 Pacific deadline the next morning, but its line misses that day's
    review.
- **The merge commit**: the code, `config/stackbot.yaml` with `card_sha256` and `fingerprint` filled in, the docs, and
  the prompt. The repo's configured author, no co-author line, no push without the owner's yes.
- **After the merge**: `Q stackbot status --line` must print the "not started" line. `Q status` must still show the
  fund side as before.

---

## 20. What it would take to earn paper status, like D09

D09 reached paper by four things: ten clean sessions in a row, sealed unchanged rules, a paper-stage build with its
own spec, and the owner's yes. A separate yes later switched on its Alpaca mirror. The stack bot would need the
same, plus what shorting adds.

1. **Evidence**, which the owner weighs.
   - The card's path: the counted run; if it passes, an audit, the lockbox (his yes), the ranks 201 to 400 look (his
     yes) and the red team (Tombstone).
   - If it fails, the bot stays UNPROVEN in shadow. The owner may still choose paper, as he did for D09, which failed
     its final. That choice is his alone.
2. **A clean record.** At least ten clean sessions in a row (D09's bar) that include a month-end decision and two
   week-end decisions, and no unexplained restatement. In practice that is about one month after 2026-12-16 at the
   earliest, because the first month-end with a decision is 2026-12-31.
3. **A paper-stage build** with its own spec and blind tests, as `research/drafts/d09-paper/SPEC.md`. What differs
   from D09:
   - **Opening-auction orders.** D09's paper book places closing-auction orders only and refuses rules that trade at
     the open. The stack trades only at the open, so its paper book needs `opg` orders, filled at the official open
     with the shadow arithmetic, and parity to the cent every night.
   - **Short orders.** These need new pre-order checks: Rule 201 (A) can be checked before the open; (B) only at the
     open, so a blocked short becomes an unfilled order, exactly as the shadow book blocks it. They also need the
     borrow charge, and a control that stays in shadow.
   - The stage record (hash-chained), `promote-to-paper` and `back-to-shadow`, the kill switch, and automatic returns
     to shadow, as D09's.
4. **The owner's yes**, with his words quoted, for the promotion.
5. **An Alpaca paper mirror**, a separate and later yes. What shorting means there:
   - **Whole shares only.** Opening-auction orders cannot be fractional (F13, A4). As far as known, Alpaca never
     allows fractional short sales either (U2).
   - **The size it needs.** Rough arithmetic, T0, from the card's expected activity, not from data: the stack holds
     about 150 names after netting at weights of about 0.1% to 1%, about 0.4% on average.
     - For whole shares to follow the weights within about 5% (ten shares or more), a 0.4% position in a $200 stock
       needs a book of about 10 x 200 / 0.004 = $500,000.
     - The smallest positions, about 0.1% in a $500 stock, need about $5,000,000.
     - At D09's mirror scale (5 x $10,000 = $50,000), most positions would round to zero shares.
     - Alpaca's paper default is $100,000 (A6). A faithful mirror needs a paper account of roughly $1M to $5M, if
       Alpaca allows that (U2). The alternative is mirroring only the largest positions, which is no longer the
       stack.
   - **A separate account.** One account cannot hold a symbol long and short at once. D09's mirror holds long
     positions in the owner's paper account and treats only its own shares as its own. A stack mirror shorting a
     name D09 holds would net against it, so it needs its own paper account (whether one login can have several is
     U2).
   - **Shorting rules** (U2): a margin-enabled account, easy-to-borrow names only, no recalls simulated. The lab's 1%
     borrow fee and bill charge stay the book's. The mirror's fills, at quotes rather than the auction (A3), would be
     a rough check only.
   - **Timing.** `opg` orders must be in before Alpaca's opening cutoff (09:28, OPERATIONS.md). The decision is made
     the evening before, so the orders could be sent overnight (whether Alpaca queues `opg` orders sent after 19:00
     for the next open is not verified).

---

## 21. Notes for the lead: where this spec had to choose, and what in the fixed design looks wrong

- **N1 15-minute bars are needed** and are not in the fixed design's data list.
  - `build_stock_panel` applies conventions 1.5 and 1.6 from them: placeholder and outage days count as days without
    a daily bar, which card R1 requires.
  - It also refuses a span without all 21 funds' bars for each year (F6).
  - D09 downloads the same bars every evening, on the same feed and through the same fence. This spec has the stack
    bot download its own, about 5 requests a day.
  - Please confirm this counts as "no new daily download". The alternative is reading D09's cache, which the design
    forbids, or building the panel with missing data allowed, which would hide real gaps.
- **N2 Funds from Alpaca for all 15** (the fixed design) against the card. Card R1 and its shadow-bot section read
  the stored files, with only USO and UUP from Alpaca (note 4 under the inclusion table).
  - Kept as fixed. It gives one vendor, one fence and one known delay, and no dependence on Yahoo's same-day volume.
  - But it changes vendor against the counted run for 13 more funds. The vendor check therefore covers all 15
    (7.8), not only USO and UUP.
  - The sector map still comes from the stored Yahoo files, through the panel builder (as in research). So on
    month-ends the decision waits for the fund tick's 16:10 refresh (7.5 f).
  - If you prefer the card's reading, only `SIGNAL_FUNDS` sourcing changes.
- **N3 The control cannot use `ls_twins.twin_decisions`** (contract section 4).
  - A whole-history twin redrawn each day reads spell lengths not yet known and would change past control holdings.
  - The spec draws live, by the card's draw order and its fallback eligibility (the choice set at the spell's start),
    with one generator `[43, 3]` whose state is stored.
  - So the control is the card's twin under its fallback rule. Its keys can outlive their choice set until the real
    spell ends.
- **N4 Contract additions for the research build** (section 3, A1 to A4).
  - A1 is a source and fund injection for `build_ls_data`.
  - A2: a decision at the data's last real session needs a trade session inside the data. The bot appends a blank
    next session, and builder A's code must accept it unread.
  - A3: per-session night and day components in `LSResult`, for an exact dollar book.
  - A4 (optional): `targets()`.
  - Without A1 and A3 the bot duplicates research code, guarded by C11 and 11.4. Worth relaying to builders A and B
    now.
- **N5 The year boundary, and a likely D09 problem** (found by reading, not run).
  - `build_stock_panel` raises `MissingStockData` when its span includes a year with no stored bars for any of the 21
    funds (F6). This spec's source supplies an empty future year (6.4, 7.4).
  - D09's decision panel reaches five sessions past the decision (`bot._future_end`). So its DECIDE and CHECK from
    2026-12-24 through 2026-12-31 reach 2027-01-04. On 2027-01-04 itself only the nine sector funds get 2027 bars,
    from that day's live bars. This looks likely to raise for the 2027 fund bars on those six sessions, which falls
    in D09's first paper weeks.
  - A synthetic test before 2026-12-24 would settle it. This spec changes nothing of D09's.
- **N6 Missed decisions carry** (8.4), as D09's holdings are carried. Cash would be just as much a guess. A carried
  monthly decision holds a month longer than the card says, and the session is marked not clean. Please confirm.
- **N7 Run time 16:17.** The margin over the feed's horizon is one minute (D09 uses four at 16:20), to have the line
  before 16:25. A later closing print is caught the next evening and restated. At 16:20 the review could often
  read "still going".
- **N8 Kill rules.** The card says "the bootstrap's kill rules apply". MASTER-PROMPT's ladder halves at p95 and
  suspends at p99. Here both are flags for a review, on the fixed design's "never to a rule change" and the owner's
  wish to keep collecting. The contract's evidence list for the L/S runner does not name `drawdown_1y`, so the bot
  can compute it from the daily csv exactly as the stock runner does.
- **N9 "Trails its control for twelve months running"** is read as: below the control at 12 consecutive month-ends.
  The other reading, twelve losing months in a row, would fire about once in 4,096 years of no edge, which is never.
- **N10 Backups.** The stack ledger should join the nightly backup (one `OPTIONAL_LEDGERS` entry, as the options bot's).
  That is outside the fixed file list and needs your yes. The decision inputs (about 3 MB each) stay out of the
  ledger and the backup.
- **N11 The fund-tick hook sends nothing on failure** (14.1), unlike the D09 and options hooks, because of the owner's
  "not a new message stream". A broken hook shows only as an unbooked session on the line.
- **N12 No look** (R5). The bot refuses to book any session on or before 2026-11-27. Real-data tests and dry runs are
  positions only, because the contract forbids returns of H043 on real data before the counted run. The bot's inputs
  necessarily include 2025 and 2026 lockbox-period data as signal history, positions only. That is how any live run
  of these rules works.
- **N13 Known limits carried over**: the member list ends 2026-08-18 (W003), so stocks added to the S&P 500 since
  cannot enter. Alpaca's rate limit is shared with D09 and the options bot (one key; about 30 calls a run here). The
  evening review's reply cap rises to 270 words for the extra sentence.

---

## Appendix A. Constants

| Name | Value | Where |
|---|---|---|
| `clock.RUN_AFTER_CLOSE` | 17 minutes | 6.1 |
| `clock.LAST_START_BEFORE_OPEN` | 100 minutes (07:50 on a 09:30 open) | 6.2 |
| decision deadline | the next session's open minus 100 minutes | 6.2 |
| `runner.SOFT_BUDGET`, `HARD_BUDGET`, `STALE_LOCK`, `DIED_AFTER` | 600, 1500, 1800 (awake), 900 seconds | 6.6 |
| quick retries, then the slow interval | 5 attempts, then every 20 minutes | 6.6 |
| `data.MISSING_LIMIT` | 0.02 of the keys wanted | 7.5 |
| `data.INPUT_SESSIONS` | 300 | 8.2 |
| `data.HISTORY_PAD` | 320 | 7.4 |
| `data.SIGNAL_FUNDS` | SPY, IEF, HYG, GLD, USO, UUP, XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY | 7.1 |
| `data.FUND_FROM` | 2016-01-04 | 7.1 |
| ^IRX staleness | retrieved after the close of s-1; last row within 5 calendar days of s-1 | 7.5 |
| vendor check | 99% of days within 50 bp (close) and 10 bp (return) | 7.8 |
| `decide.INPUTS_KEPT` | 20 decision days | 8.3 |
| `control.SEED` | (43, 3) | 9.3 |
| `book.NO_BOOK_ON_OR_BEFORE` | 2026-11-27 | R5 |
| `book.MONEY_TOL`, `WEIGHT_TOL`, `RETURN_TOL` | $0.005, 1e-12, 1e-12 | 10.6, 11.3 |
| borrow fee | 0.01 a year, calendar days / 360, on the short side | 10.2 |
| kill levels | p95 and p99 of `bootstrap_max_drawdown(..., horizon=252)` | 11.6 |
| notice | 12 month-ends | 11.7 |
| line decimals | today 2, since start 1, gross 0 | 13.1 |

## Appendix B. Reason texts (exact)

| Name | Text |
|---|---|
| `NOT_BOOKED_BARS` | `not booked (Alpaca had no daily bar for {n} of {m} stocks at {HH:MM} New York)` |
| `NOT_BOOKED_FEED` | `not booked (Alpaca could not be reached: {error})` |
| `NOT_BOOKED_IRX` | `not booked (the stored ^IRX file was last refreshed before the close of {prev}; the book needs ^IRX through {prev})` |
| `NOT_BOOKED_PANEL` | `not booked (the data could not be assembled: {error})` |
| `NO_DECISION_FUND` | `no decision (Alpaca had no daily bar for {fund} on {d})` |
| `NO_DECISION_SECTORS` | `no decision (the stored sector-fund files end {last}; month-end decisions need {d})` |
| `NO_DECISION_LIST` | `no decision (the top-200 list of {month} could not be made: {error})` |
| `NO_DECISION_BLANK` | `no decision (the next session's market data was not blank)` |
| `NO_DECISION_CARD` | `no decision: the card file differs from the sealed one` |
| `NO_DECISION_PARAMS` | `no decision: the card's strategy or seeds differ from config/stackbot.yaml` |
| `NO_DECISION_CODE` | `no decision: the rule code changed since it was sealed` |
| `MISSED` | `no decision: missed (no run started before {HH:MM} New York on {d})` |
| `FAILED` | `no decision: its inputs were still incomplete at {HH:MM} New York on {d}` |
| `REPLAY` | `self-check: the decision of {d} did not replay identically` |
| `RECONCILE` | `self-check: the {book} book does not reconcile` |
| `ENGINE` | `self-check: the {book} book differs from the engine` |
| `UNEXPLAINED` | `a restatement of the {book} book could not be explained` |
| `NO_RUN` | `no run has started for {d} (due {HH:MM} New York)` |
| `DIED` | `a run started at {HH:MM} New York died before it finished` |
| `KILLED` | `a run started at {HH:MM} New York hung and was stopped` |
| `LEDGER` | `its ledger could not be read (var/stackbot/state.db)` |
| `WARN_P95` | `{dd:.1f}% below its peak, past the counted run's 95% one-year level ({p95:.1f}%); a review is due` |
| `WARN_P99` | `{dd:.1f}% below its peak, past the counted run's 99% one-year level ({p99:.1f}%); a review is due` |
| `WARN_NOTICE` | `behind its control at 12 month-ends running; a review is due` |

`{error}` is at most 120 characters of the exception's text, which never contains a key.
