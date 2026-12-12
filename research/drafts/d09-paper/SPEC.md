# D09's paper stage: specification

Written 2026-12-11 (Pacific) on branch `d09-paper`, cut from main 9b93c30, before any code. Two people work from
this document. A builder implements it. A separate tester writes tests from this document alone, without seeing the
builder's code. Where the build and this document disagree, the build is wrong. **Paper only**: nothing here places
a real-money order, reaches a live endpoint or reads a live key.

Why it exists. D09, the UNPROVEN stock bot, reached ten clean shadow sessions in a row on 2026-12-11. In this build
`qlab stockbot promote-to-paper` always refuses, because there is no order code to promote to (`promotion_check` in
`qlab/stockbot/bot.py`). Asked "When should D09's paper stage be built?", the owner answered "right now" (2026-12-11,
about 16:35 Pacific). On 12-10 he asked whether the lab "can actually place stuff in alpaca", so he wants to see
paper orders in his Alpaca paper account in time.

What this build does **not** do: promote D09, or switch the Alpaca mirror on. Each needs the owner's own yes after
the build (section 13).

Words used here:
- **shadow book**: what the stock bot books today in `var/stockbot/state.db` (would-be fills at the official close).
- **paper book**: the new order book in `var/stockbot/paper.db` (section 4). It is the lab's own simulator.
- **mirror**: the optional copy of the paper orders to Alpaca's paper account (section 5).
- **acted stage** of a session: the stage the bot actually ran that session's DECIDE in (3.3).
- **paper stage N** (an "epoch"): one stretch in stage paper, numbered by the stage event that began it.
- New York time throughout. A full day closes at 16:00 and decides 15:47 to 15:58. An early-close day closes at
  13:00 and decides 12:47 to 12:58.

---

## 0. The design in one screen

1. **One source of truth for the stage**: a new append-only table `stage_events` in `var/stockbot/state.db`, chained
   by hashes. `config/stockbot.yaml` keeps `stage: shadow` for good. Any other value there is a hand edit: the bot
   then acts in shadow, sends one alert and the session is not clean (3.3).
2. **Promotion** (`promote-to-paper --owner-yes --owner-words "..."`) checks ten clean sessions in a row, no
   suspension, the owner's yes, and that nothing is waiting to be booked. It records an event that takes effect at the
   next DECIDE. The paper book starts from the shadow book's holdings at that moment. **Back to shadow** is one command
   on the owner's word. The kill switch, a parity error or a failed paper write also send the bot back to shadow by
   themselves. Nothing ever returns the bot to paper by itself (3.4 to 3.6).
3. **In stage paper**, each closing trade of D09's own book becomes a closing-auction (`cls`) order. It uses the
   order types, states and id format of `qlab/execution/broker.py` and lives in its own file, `var/stockbot/paper.db`
   (never `var/paper.db`). The orders are written right after the decision commits. They fill in CLOSE_BOOK at the
   official close, with the shadow book's own cost and size arithmetic. So the paper book equals the shadow book, and
   CHECK proves it to the cent every night. A difference is an error: the session is not clean and the bot goes back
   to shadow (section 4).
4. **D09's rule is untouched.** The paper path reads a committed decision and never feeds anything into one. The
   coin-flip control stays shadow-booked. D09 never sells at the open (4.5).
5. **The Alpaca paper mirror** (`alpaca_paper_mirror` in `config/stockbot.yaml`, off by default) acts only in stage
   paper, after the paper orders are written. It sends whole-share `cls` market orders at a fixed **5 times** D09's
   book (section 5.2). It never sends at or after 15:49:30, 30 seconds before Alpaca's 15:50 cutoff, and never on
   early-close days. It sells only shares it bought itself, never shorts and never borrows. It reads fills at CLOSE_BOOK
   and CHECK, reports slippage, whole-share gaps and partial fills, and reconciles. Every mirror problem is a warning,
   tracked as mirror health. The mirror never touches the paper book or the clean count.
6. Dry runs and replays never send anything. `var/stockbot/paper.db` joins the daily backup.

---

## 1. Ground rules (each is tested in section 9)

- **R1 Paper only.** The only order destinations are:
  - the paper book (`var/stockbot/paper.db`);
  - optionally, Alpaca's paper endpoint through `qlab.execution.alpaca_paper.AlpacaPaper`, unchanged. It requires a
    base URL of exactly `https://paper-api.alpaca.markets` and a key id starting `PK`, and it re-checks every request
    URL.

  Nothing in the stock bot takes a URL from configuration. In `qlab/stockbot/*.py` the text `api.alpaca.markets`
  may appear only as part of `paper-api.alpaca.markets`.
- **R2 D09 is frozen.** None of the following changes:
  - `qlab/stocks/` (rules, panel, engine, costs, twins);
  - `qlab/stockbot/clock.py`, `fingerprint.py`, `control.py`, `universe.py` and `feed.py`;
  - the D09 entry of `config/stockbot.yaml`: strategy, params, capital_fraction, card, proven, failed_conditions,
    and fingerprint `60019a4486f13fcd`;
  - the decision's timing: 15:47 to 15:58, reading bars that end by 15:30.

  The paper path only reads what a decision committed. Tests T9 and T10 prove that paper and shadow decide
  identically.
- **R3 Untouched areas.** Do not change:
  - `config/bots.yaml` and `qlab/data/minute.py`, the data fence;
  - `ops/` and launchd, `prompts/` and `qlab/optionsbot/`;
  - `qlab/live/`, which holds the fund tick;
  - `qlab/execution/`: `broker.py`, `sim.py` and `alpaca_paper.py` are imported but never edited;
  - `config/system.yaml`. The stock bot only reads it. Its `execution.alpaca_paper.enabled` stays false and is not
    reused.

  The only shared module that changes is `qlab/backup.py`, by one dictionary entry (section 8). Its existing tests
  stay unchanged and passing.
- **R4 Secrets never pass through anyone.** No person or agent reads `.env` or prints a key. At the moment the mirror
  needs them, the code reads `ALPACA_PAPER_KEY_ID` and `ALPACA_PAPER_SECRET_KEY` from the environment, or from `.env`
  through `alpaca_paper._read_env_file`, as `AlpacaPaper.from_config` already does. These are the same names the
  market-data code uses. Key values never reach a log, a message, a database, an exception or a `repr`. Tests use
  fake keys (`PKTEST...`) and a fake transport, and no test touches the network.
- **R5 Failing closed, and the clean count.** The paper book and the clean-session count never depend on the mirror.
  A mirror failure:
  - is a WARNING, recorded as mirror health;
  - never blocks or delays the paper book;
  - never makes a session not clean.

  A parity difference between the paper book and the shadow book IS an error. That session is not clean.

---

## 2. Facts this design rests on

### 2.1 From the code and the live ledger (read 2026-12-11; the ledger was read from a scratch copy)

- **F1** D09 decides at 15:47 and stops starting at 15:58 (`clock.py`). On the nine live sessions that recorded a
  finish time (12-01 to 12-11; 11-30 has none), its decisions finished between 15:47:31 and 15:49:10 (12-01 the
  latest). Bank W002 says a decision must finish by 15:50 to fit a real closing-auction order. A decision that
  finishes after 15:50 already makes the session not clean (rule E).
- **F2 D09 never sells at the open.** `_bars_from_nights` in `qlab/stocks/rules.py` sets `W[d+1, b] = N[d]`, so every
  target the bot records has `next_bars == night`, and OPEN_BOOK's sale condition never holds. The control copies its
  pair's weights. The live ledger agrees: in ten sessions there is no OPEN_BOOK fill and no target row whose
  `next_bars` differs from `night`.
- **F3** D09 buys up to 2 stocks a session at 5% of its book each and holds each for 10 sessions, so it holds at
  most 20. That makes it fully invested at steady state. After 12-11 it held 19 positions (95%), with book equity
  $9,620.38. Its first sales are at the close of 2026-12-14.
- **F4 The shadow book's arithmetic** (`StockBot.close_book`):
  - Holdings are weights of the book's equity.
  - The day's return comes from `qlab.stocks.engine.run`.
  - A trade fills at the official close. Its shares are the traded weight times the equity after the day's
    return, divided by the price. Its cost is the traded weight times that equity times `StockBot._rate`
    (conventions 1.4).
  - Each held position's shares are re-stated at every close as weight × equity / close. Weights stay constant, and
    the drift this implies is never traded and costs nothing.
- **F5** `qlab/execution/sim.py` (`SimBroker`) keeps shares and cash. A buy's quantity is fixed when it is submitted
  and limited by the sleeve's cash, and held shares change only through fills. It cannot reproduce F4 to the cent,
  so the paper book reuses `broker.py`'s types and lifecycle, not `SimBroker` (4.1).
- **F6** `AlpacaPaper.mirror_targets` brings the whole account to its targets. It sells any symbol the account holds
  that is not among them, which would include shares the owner or another bot bought. D09's mirror never calls it.
- **F7** `promotion_check` (`bot.py`, about lines 1809-1819) always refuses in this build.
- **F8** `config/stockbot.yaml` has a `stage` key, and `parse` accepts `shadow` and `paper`. An existing test
  (`tests/test_stockbot.py`, about line 474) requires the real file to say `shadow`. STOCK-BOT.md section 1 presents
  the key as the switch.
- **F9** `qlab/backup.py` has `LEDGERS` (three required) and `OPTIONAL_LEDGERS`. The `lab` fixture in
  `tests/test_backup.py` creates only the three. `test_the_source_ledgers_are_never_written` hashes every `LEDGERS`
  path.
- **F10** The existing tests call `cli.cmd_stockbot` with namespaces that have only `action`, `arg`, `dry_run` and
  `owner_yes`.
- **F11** The fund side's kill switch is the file `var/KILL` (`qlab/live/paths.py`; `qlab kill`).

### 2.2 From Alpaca (pages opened 2026-12-11)

- **A1 The closing-auction cutoff.** "CLS orders submitted after 3:50pm but before 7:00pm ET will be rejected." `cls`
  orders submitted after 7:00 pm are queued for the next day's closing auction. Unfilled `cls` orders are cancelled
  after the close. [1][2]
- **A2 Early-close days.** No page I opened gives the `cls` cutoff on early-close days. **Unverified**, so the mirror
  sends nothing on early-close days.
- **A3 Paper accepts `cls`.**
  - Alpaca's launch post says `cls` is available "including paper trading simulator" [4].
  - A June 2026 forum thread shows paper MOC orders filling, some only partly, at the 16:00 close [6].
  - An Alpaca staff member says in the forum (2021, 2023, 2026) that paper fills market-on-close orders at the
    current quote (the ask for buys, the bid for sells), not at the auction price [5][6][7].
  - The official paper-trading page says paper fills follow real-time quotes (NBBO) [3]. It does not mention
    auction orders.
- **A4 Fractions.** `qty` "Can be fractionable for only market and day order types". `notional` works only for
  market orders with `day`. The order-type table marks OPG and CLS "No" for fractional orders. So mirror orders are
  whole shares. [1][2]
- **A5 `client_order_id`.** It is "<= 128 characters", "Client unique order ID". What happens when an id is reused is
  **not documented** [2]. The safer behaviour:
  - never reuse an id, and look it up before trusting a resend;
  - send each order at most once;
  - keep ids within 48 characters from `[A-Za-z0-9._-]`. This is a margin of our own, not a documented limit.
- **A6 Partial fills.** In paper, orders "will receive partial fills for a random size 10% of the time" [3]. Staff
  say paper `cls` orders "may expire before filling completely" [6]. Paper does not simulate dividends, queue
  position or market impact. The default balance is $100k [3].
- **A7 Endpoints used** (paper host only):
  - `GET /v2/clock`: `timestamp`, `is_open`, `next_open`, `next_close` [8];
  - `GET /v2/account`: `status`, an enum that includes `ACTIVE`, plus `cash`, `equity`, `buying_power`,
    `trading_blocked` and `account_blocked` [9];
  - `GET /v2/positions`, as `AlpacaPaper.positions()` already reads it;
  - `POST /v2/orders`: HTTP 403 means insufficient buying power, 422 means unrecognized input [2];
  - `GET /v2/orders:by_client_order_id?client_order_id=...`, which returns `status`, `filled_qty` and
    `filled_avg_price` [10].

[1] https://docs.alpaca.markets/docs/orders-at-alpaca
[2] https://docs.alpaca.markets/reference/postorder
[3] https://docs.alpaca.markets/docs/paper-trading
[4] https://alpaca.markets/blog/websocket-moc-cors/ (2019-07-18)
[5] https://forum.alpaca.markets/t/accurate-opg-and-cls-prices-for-paper-trading/3762 (staff replies 2021)
[6] https://forum.alpaca.markets/t/paper-moc-orders-partially-fill-remainder-expires-same-setup-on-live-works/19155 (2026-06-24)
[7] https://forum.alpaca.markets/t/opening-and-closing-market-prices-in-paper-trading/11664 (staff reply 2023)
[8] https://docs.alpaca.markets/us/reference/legacyclock.md
[9] https://docs.alpaca.markets/reference/getaccount-1
[10] https://docs.alpaca.markets/reference/getorderbyclientorderid

Sources [5] to [7] are forum replies by an Alpaca staff member, not documentation. The design treats them as
"probably true" and never depends on them. They are why the mirror's fills count only as a rough check (5.6).

### 2.3 The lab's memory (checked before designing)

- **Lessons** (`research/memory/lessons.yaml`): D09 (both entries), D06, D08, league-4, H004, H007, H040, H041, and
  h004_month_end_rebalancing_flow_v1 (both entries).
- **`qlab memory search`**, run on a scratch copy of `var/lab.db`, for: execution, parity, stock bot, paper, alpaca,
  slippage, fill, mirror, shadow and D09.
  - It returned hypothesis records only: L03, L13, O01, O02, O03, D01-D09, H004, H005, H007, H010, H013-H020, H024,
    H027, H029, H035, H037, H039, L02, L05, L07, L08, L12, R001.
  - No lesson on order execution or parity exists yet: nothing in the lab has ever placed an order.
- **The bank** (`research/bank/bank.yaml`): B012-B034 and W001-W006.
- **What shaped this design.** These lessons shape the design only, never a parameter:
  - W002: a decision must finish by 15:50. This sets the mirror's cutoff and margin.
  - B030: a phase already booked is never downgraded. The paper path never undoes a shadow phase.
  - B014: today's decision runs before older bookkeeping. Orders never wait on older paper bookkeeping.
  - B022 and W001: a data revision must be told apart from a bug. Parity compares the two books, never two
    re-decisions.
  - W005: the options bot's free quotes are altered and its fill checks one-sided. The mirror's fills are a rough
    check, never the book.

---

## 3. The stage

### 3.1 Where it lives

The stage lives in the table `stage_events` in `var/stockbot/state.db`. That table is the one source of truth.

- Only these write to it: `promote-to-paper`, `back-to-shadow`, the three automatic returns (3.6), and the replay
  and dry-run seeding (7.4). The last writes only into temporary copies.
- `config/stockbot.yaml` keeps `stage: shadow`. The key stays because existing configs and tests carry it. Its only
  remaining use is the hand-edit check.
- `parse` still accepts `paper`, so a hand edit loads and is then caught, rather than crashing the bot.

### 3.2 The table

Created by `Ledger.__init__` in its `SCHEMA` (`CREATE TABLE IF NOT EXISTS`):

```sql
CREATE TABLE IF NOT EXISTS stage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,                 -- when recorded: UTC, ISO 8601 to the second (as ledger._now())
    to_stage TEXT NOT NULL,           -- 'shadow' or 'paper'
    effective_session TEXT NOT NULL,  -- YYYY-MM-DD: the first session whose DECIDE acts in to_stage
    cause TEXT NOT NULL,              -- see CAUSES below
    owner_yes INTEGER NOT NULL,       -- 1 only when cause is 'owner'
    owner_words TEXT NOT NULL,        -- the owner's words as relayed, quoted exactly; '' when none
    clean_in_a_row INTEGER NOT NULL,  -- Ledger.clean_counts() when recorded
    clean INTEGER NOT NULL,
    sessions INTEGER NOT NULL,
    last_booked_session TEXT,         -- the last session with all five phases final when recorded, or NULL
    detail TEXT NOT NULL,             -- JSON text, json.dumps(..., sort_keys=True)
    prev_sha TEXT NOT NULL,           -- the previous row's sha; '' for the first row
    sha TEXT NOT NULL);
```

- `CAUSES = ("owner", "kill_switch", "parity_error", "paper_failure", "promotion_incomplete", "replay", "dry_run")`.
- `sha` is the lowercase hex SHA-256 of the UTF-8 text of
  `json.dumps([prev_sha, id, at, to_stage, effective_session, cause, owner_yes, owner_words, clean_in_a_row, clean,
  sessions, last_booked_session, detail], separators=(",", ":"))`, where `detail` is the stored JSON text.
- Recording a row is one transaction:
  1. insert the row with `sha = ''`;
  2. compute the sha with the new id and update the row;
  3. set the flag `stage_head` to `{"id": <id>, "sha": <sha>}` through the flags table.

  `Ledger.dump()` includes `stage_events`, with `at` removed as for the other tables.
- **The stage of session S** comes from the in-force event: the event with the largest `id` among those whose
  `effective_session <= S`. The stage is that event's `to_stage`, or `shadow` when there is none.
  - The epoch (paper stage number) is the in-force event's `id` when that event is a paper event, and None
    otherwise.
  - Two events can share an effective session, for example a promotion and an immediate back-to-shadow. The later
    one wins.

### 3.3 Reading the stage; hand edits

New module `qlab/stockbot/stage.py`:

- `STAGES = ("shadow", "paper")`, `CAUSES` as above, and `MIN_CLEAN = 10`.
- `events(ledger) -> list[dict]`: every row in id order. A ledger whose file lacks the table (an older ledger opened
  read-only) has no events.
- `verify(ledger, cfg) -> list[str]` lists the hand edits it finds, as plain sentences beginning exactly as below.
  An empty list means the record is sound.
  1. `config/stockbot.yaml says stage: <value>; the stage is not set there and must say shadow`, when `cfg.stage`
     is not `shadow`.
  2. `the stage record was changed outside the bot (event <id>)`, when a row's `prev_sha` is not the previous row's
     `sha` (or `''` for the first row), or its `sha` does not match the formula.
  3. `the stage record was changed outside the bot (its last event is <id or none>, the bot recorded <head id or
     none>)`, when the flag `stage_head` disagrees with the last row: a missing flag while rows exist, a flag while
     no row exists, or a different id or sha.
  4. `stage event <id> is not one the bot writes (<reason>)`. Reasons:
     - `to_stage` not in STAGES;
     - `cause` not in CAUSES;
     - a paper event whose cause is not `owner`, `replay` or `dry_run`;
     - a paper event with cause `owner` and `owner_yes != 1`, an empty `owner_words`, or `clean_in_a_row < 10`;
     - an `effective_session` that is not an exchange session.
  5. `stage event <id> came from a <cause> and does not belong in the live ledger`, for cause `replay` or
     `dry_run` when the ledger's path resolves to `BotPaths.live().state_db`.
- `stage_at(ledger, cfg, session) -> StageView`. `StageView` is a frozen dataclass with these fields:
  - `stage`: the stage as recorded for the session;
  - `acting`: equal to `stage` when `problems` is empty, otherwise `shadow`;
  - `epoch`: the paper stage number, or None;
  - `event`: the in-force row as a dict, or None;
  - `problems`: a tuple of strings.

  The bot adds one more problem: when the stage is paper and `var/stockbot/paper.db` has no `epochs` row for the
  epoch, it adds `the paper book var/stockbot/paper.db has no paper stage <epoch>`.
- `effective_session(ledger, now, *, before_runup: bool) -> pd.Timestamp`. Here today is the New York date of `now`.
  - The answer is **today** when today is a session and today's DECIDE has no phase record. When
    `before_runup=True`, `now` must also be earlier than `clock.times(today)["DECIDE"] - clock.QUIET_BEFORE_DECIDE`:
    15:32 on a full day, 12:32 on an early close.
  - Otherwise it is the first session after today.

**What a stage problem does.** At DECIDE the bot reads `stage_at` for the session. When there are problems:

- It acts in shadow: no paper order and no mirror.
- It adds `stage record problem: <problems joined with '; '>` to the session's `why`, so the session is not clean.
  This is written in the decision's own transaction.
- It sends one ERROR alert with cause `stage:problem` (text in 6.7). The ledger's `alert_once` makes it once per
  session.
- It records an incident with cause `stage:problem`.

A hand edit therefore never gives orders, and it costs the clean streak. Any further promotion then needs ten new
clean sessions.

**What DECIDE records.** Each DECIDE phase record (DONE, or SKIPPED through `skip_decide` or `_carry`) gains the key
`"stage": "paper"` and `"epoch": <n>` when it acted in paper. When it acted in shadow because of problems, it gains
`"stage": "shadow"` and `"stage_problems": [...]`. A normal shadow session's record gets no new key, so shadow
records stay as they are today. CLOSE_BOOK and CHECK of a session follow its **acted stage**: the `stage` key of its
DECIDE record, with `shadow` when the key is absent. They never recompute it.

### 3.4 `promote-to-paper`

`promotion_check(bot, owner_yes: bool, now=None) -> tuple[bool, str]`. When `now` is None it uses the real New York
time. It returns the first failed check, in this order, as `(False, text)`:

1. `refused: <n> clean session(s) in a row (<clean> of <sessions> in all); ten in a row are needed, and the count
   restarts after any session that is not clean` (the existing text).
2. `refused: the bot is suspended by its stop rules` (the existing text).
3. `refused: the stage record has a problem: <problems>`.
4. `refused: the bot is already in the paper stage (since <effective_session>)`, when the stage at the effective
   session would already be paper.
5. For each rule in `cfg.rules`, in order:
   - `refused: <id>'s rule code is <not sealed|CHANGED>; only a sealed, unchanged rule can go to paper`, from
     `fingerprint_state`.
   - `refused: <id> sells at the open (<strategy>); this build places closing-auction orders only`. This applies when
     the rule's `(W, N)` on `fingerprint.fingerprint_panel().for_rules()` fail
     `numpy.allclose(W[1:, 0, :], N[:-1, :], atol=1e-12, rtol=0)`.
   - `refused: no rules are configured` when the list is empty. The clean count normally refuses first.
6. `refused: the Alpaca paper mirror is switched on in config/stockbot.yaml; switch it off for the promotion and turn
   it on later with its own yes`.
7. `refused: the kill switch is on (<kill file path>)`.
8. `refused: <YYYY-MM-DD> <PHASE> is not done yet; promote between sessions (after the day's CHECK, about 16:50 New
   York time)`. This names the first unfinished phase. The check covers every session from the ledger flag
   `first_session` up to the last session before today, plus today when today's DECIDE has a record. Each such
   session must have all five phases DONE or SKIPPED.
9. `refused: the decision's run-up has started (<HH:MM> New York); promote after today's CHECK (about 16:50 New York
   time)`. This applies when today is a session, today's DECIDE has no record, and `now` is at or after the run-up
   start. `<HH:MM>` is that start, 15:32 on a full day or 12:32 on an early close, not the current time.
10. `refused: the owner's yes is needed (pass --owner-yes only when the owner has said so)` (the existing text).

When every check passes it returns `(True, "ready: <n> clean sessions in a row (<clean> of <sessions> in all), not
suspended, nothing waiting to be booked; the paper stage would start with the decision of <E>")`, where
`E = effective_session(ledger, now, before_runup=True)`.

`StockBot.promote_to_paper(owner_words: str, now=None) -> dict` runs the promotion:

- **Refusals.** It runs `promotion_check(self, True, now)`. If that fails, it raises `PromotionRefused(text)`, a
  new exception in `bot.py`. If `owner_words` is empty or only spaces, it raises `PromotionRefused("refused: quote
  the owner's words with --owner-words")`.
- **The event.** It records a stage event with these values:
  - `to_stage 'paper'`, `cause 'owner'`, `owner_yes 1`, and `owner_words` as given;
  - the three clean counts;
  - `last_booked_session` L, the last session with all five phases final. By check 8 it is also the last session
    with a DECIDE record;
  - `effective_session` E;
  - `detail` = `{"opening_equity": {<rule>: <equity>}, "positions": {<rule>: <n>}, "now": "<New York ISO>"}`.
- **The takeover.** It creates `var/stockbot/paper.db` and opens epoch `<event id>` (4.2) with the shadow book as
  it stands. This works because nothing is waiting to be booked (check 8). For each rule:
  - its `positions` rows (book `rule`: key, weight, shares, entry_session and entry_price) become the epoch's
    positions, and also `positions_eod` rows for session L, with `close` NULL;
  - an **opening mark** for session L: `equity` = the state.db mark of (L, rule, book `rule`); `positions_value` =
    Σ weight × equity; `cash` = equity − positions_value; `ret`, `cash_accrual`, `pnl` and `cost_frac` all 0;
    `held` = the number of positions; `opening` = 1.
  - one `OPENING` event per position, plus one `EPOCH_OPENED` event.
- **A failed takeover.** If anything in the takeover fails, it records a second stage event with `to_stage
  'shadow'`, `cause 'promotion_incomplete'` and the same effective session, so that session stays shadow. It then
  re-raises.
- **The message.** It posts the promotion message (6.6) through `self.notifier`, recorded in the ledger's
  `messages` table with session E, phase `STAGE` and slot `event:<id>`.
- **The return value**: `{"event": id, "epoch": id, "effective_session": "YYYY-MM-DD", "last_booked_session":
  "YYYY-MM-DD", "opening_equity": {...}, "positions": {...}}`.

The CLI command holds `var/stockbot/lock` while this runs (section 7). A run that is going makes it print "a
stock-bot run is going; try again in a minute" and exit 1.

### 3.5 Back to shadow, on the owner's word

`StockBot.back_to_shadow(owner_words: str | None = None, now=None) -> dict`:

- When the stage at `E = effective_session(ledger, now, before_runup=False)` is already shadow, it returns
  `{"already": "shadow"}` and writes nothing.
- Otherwise:
  1. It records an event with `to_stage 'shadow'`, `cause 'owner'`, `owner_yes 1`, `owner_words` (or `''`) and
     effective session E.
  2. It marks the open epoch ended in `paper.db` (`ended_from` E, `ended_at`, `end_cause 'owner'`).
  3. It posts the back-to-shadow message (6.6).
  4. It returns `{"event": id, "effective_session": "YYYY-MM-DD", "ended_epoch": n}`.
- It has no other checks: stopping must be easy. Paper sessions before E finish their bookkeeping as paper.
- The mirror sends nothing from E on. It sells nothing on its own. What it still holds stays in the Alpaca paper
  account until the owner closes it himself. The message and `status` list those holdings.

### 3.6 Automatic returns to shadow (fail closed; never automatic the other way)

Each automatic return records an event with `owner_yes 0` and `owner_words ''`, ends the open epoch with the same
cause, and posts the matching message (6.6). Each acts only when the stage at its effective session is still
paper; otherwise nothing is recorded.

| Cause | When | Effective session | The session it happened in |
|---|---|---|---|
| `kill_switch` | at the start of a DECIDE whose stage is paper, when `bot.paths.kill_file` exists | that same session T, which then acts in shadow | stays clean if nothing else went wrong: it was the owner's stop |
| `paper_failure` | the paper orders of a paper session could not all be recorded (an exception, or any order REJECTED, 4.4) | the first session with no DECIDE record | not clean (the parity check at CHECK finds the missing orders) |
| `parity_error` | CHECK of a paper session finds a difference (4.7) | the first session with no DECIDE record | not clean |

The kill switch ends the paper stage without closing anything. A sale the rule did not decide would be a new
decision, so neither the paper book nor the mirror sells. Removing the kill file (`qlab unkill`) does not restore
paper. A return to paper always needs `promote-to-paper` and the owner's yes.

### 3.7 What `status` shows

`StockBot.status()` takes the stage from `stage_at(ledger, cfg, today)`, never from `cfg.stage`, and adds keys
`stage_view`, `paper` and `mirror`. `format_status` prints the lines below; tests check them as substrings.

- **Shadow, record sound.** The first line is unchanged:
  `Stock bot: stage SHADOW (PAPER: no orders), capital $10,000.00`. The next line is
  `Stage record: verified; shadow since the start (no promotion yet)`, or, after a paper stage,
  `Stage record: verified; shadow since <E> (<cause words>)`. The cause words are:
  - `owner`: `the owner's word`;
  - `kill_switch`: `the kill switch`;
  - `parity_error`: `the paper book differed from the shadow book`;
  - `paper_failure`: `its paper orders could not be placed`;
  - `promotion_incomplete`: `the promotion could not be completed`.
- **A stage problem.** The first line is the shadow line, followed by
  `STAGE RECORD PROBLEM: <problems>. The bot acts in shadow (no orders) and these sessions do not count as clean.`
- **Paper.** The first line is `Stock bot: stage PAPER since <E> (paper stage <n>: orders go to the lab's own
  simulator, var/stockbot/paper.db), capital $10,000.00`. It is followed by
  `Stage record: verified; promoted on the owner's yes ("<words>"), recorded <YYYY-MM-DD HH:MM> New York`.
- **The clean line.** In shadow it is unchanged: `... (ten in a row are needed before paper)`. In paper it ends
  `(paper stage since <E>)`.
- **Paper, the book.** In paper:
  - `Paper book: equity $<x> after <session>; <n> position(s); orders on <session>: <k>, <f> filled`;
  - `Paper book against the shadow book: matched on <m> of <k> session(s) checked`, or
    `... DIFFERED on <session>: <first difference>`.
- **The mirror.** One of:
  - `Alpaca paper mirror: off`;
  - `Alpaca paper mirror: on, 5 times the book in whole shares; it holds what it bought: <TICKER qty, ...|nothing>;
    sessions without a mirror warning: <a> of the last <b>`;
  - `Alpaca paper mirror: on in config/stockbot.yaml, but the stage is shadow: it sends nothing`.
- **After a paper stage ended.**
  - `Paper stage <n>: <first> to <last>, <k> order(s), the paper book matched the shadow book on <m> of <s>
    session(s)`;
  - when the mirror still holds shares, `The Alpaca paper account still holds what the mirror bought in paper stage
    <n>: <TICKER qty, ...>. The bot sends nothing more; the owner can close them in Alpaca's dashboard.`
- **The last three stage events**, each on one line.

---

## 4. The paper book

### 4.1 What it is, and why it is not `sim.py`

The paper book is the lab's own simulator for D09: the book of record for orders and fills in stage paper.

- **It uses `broker.py`'s order model.** It uses `Order`, `OrderState`, `Side`, `TIF.CLS` and
  `broker.client_order_id`, and it follows the lifecycle written in `broker.py`'s docstring.
- **It books with the shadow book's arithmetic (F4).** Each order's size is a weight of the book's equity, filled at
  the official close for that weight × the equity at the close. This is the only way the paper book can equal the
  shadow book to the cent, and it is the backtest's own convention, so a later PAPER-PROVEN review compares like with
  like.
- **`sim.py` is not used for D09 (F5).** Its fills are in shares sized at submission.
- **What it keeps** (MASTER-PROMPT section 12):
  - cash, positions and entry price. D09 never adds to a position, so the average cost is the entry price.
  - equity, from the engine's arithmetic, with dividends through total-return nights as in shadow;
  - every lifecycle step as an event.
- **Share-level reality is the mirror's to show** (section 5): whole shares, drift, Alpaca's quote-based fills.

New module `qlab/stockbot/paper.py`, class `PaperBook(path, readonly=False, clock=None)`:

- `path` is `BotPaths.paper_db`, which is `<root>/paper.db`, so `var/stockbot/paper.db` live. It is never
  `var/paper.db`.
- The file is created only by a promotion or by seeding. The bot never creates it in shadow.
- `readonly=True` opens an existing file read-only, and a missing file means "no paper book".
- `clock` returns UTC ISO strings, as `SimBroker` does.

### 4.2 The file and its tables

`symbol` is the lab's key (as `Order.symbol` in the fund simulator) and `ticker` is the exchange ticker
(`StockBot.ticker`). `bot_id` is the rule id, `D09`.

```sql
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
    -- ('mode','paper'), ('schema','1'), ('created_at', UTC ISO)
CREATE TABLE IF NOT EXISTS epochs (epoch INTEGER PRIMARY KEY, first_session TEXT NOT NULL, opened_from TEXT,
    opened_at TEXT NOT NULL, cause TEXT NOT NULL, ended_from TEXT, ended_at TEXT, end_cause TEXT);
CREATE TABLE IF NOT EXISTS orders (client_order_id TEXT PRIMARY KEY, epoch INTEGER NOT NULL, bot_id TEXT NOT NULL,
    session TEXT NOT NULL, phase TEXT NOT NULL, symbol TEXT NOT NULL, ticker TEXT NOT NULL, side TEXT NOT NULL,
    qty REAL, tif TEXT NOT NULL, ref_price REAL, strategy_weight REAL NOT NULL, target_weight REAL NOT NULL,
    traded_weight REAL NOT NULL, sell_all INTEGER NOT NULL, state TEXT NOT NULL, reason TEXT NOT NULL,
    filled_qty REAL, fill_price REAL, raw_price REAL, cost REAL, notional REAL, cost_rate REAL, gap_qty REAL,
    created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS fills (client_order_id TEXT PRIMARY KEY, epoch INTEGER NOT NULL, bot_id TEXT NOT NULL,
    session TEXT NOT NULL, phase TEXT NOT NULL, symbol TEXT NOT NULL, side TEXT NOT NULL,
    traded_weight REAL NOT NULL, qty REAL NOT NULL, price REAL NOT NULL, price_source TEXT NOT NULL,
    notional REAL NOT NULL, cost REAL NOT NULL, cost_rate REAL NOT NULL, ts TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS positions (epoch INTEGER NOT NULL, bot_id TEXT NOT NULL, symbol TEXT NOT NULL,
    weight REAL NOT NULL, shares REAL NOT NULL, entry_session TEXT NOT NULL, entry_price REAL,
    PRIMARY KEY (epoch, bot_id, symbol));
CREATE TABLE IF NOT EXISTS positions_eod (epoch INTEGER NOT NULL, session TEXT NOT NULL, bot_id TEXT NOT NULL,
    symbol TEXT NOT NULL, weight REAL NOT NULL, shares REAL NOT NULL, close REAL, entry_session TEXT NOT NULL,
    entry_price REAL, PRIMARY KEY (epoch, session, bot_id, symbol));
CREATE TABLE IF NOT EXISTS marks (epoch INTEGER NOT NULL, session TEXT NOT NULL, bot_id TEXT NOT NULL,
    equity REAL NOT NULL, cash REAL NOT NULL, positions_value REAL NOT NULL, ret REAL NOT NULL,
    cash_accrual REAL NOT NULL, pnl REAL NOT NULL, cost_frac REAL NOT NULL, held INTEGER NOT NULL,
    opening INTEGER NOT NULL, PRIMARY KEY (epoch, session, bot_id));
CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, epoch INTEGER,
    session TEXT, bot_id TEXT, order_id TEXT, kind TEXT NOT NULL, detail TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS parity (session TEXT NOT NULL, epoch INTEGER NOT NULL, bot_id TEXT NOT NULL,
    item TEXT NOT NULL, symbol TEXT NOT NULL, field TEXT NOT NULL, paper TEXT, shadow TEXT, ok INTEGER NOT NULL,
    PRIMARY KEY (session, bot_id, item, symbol, field));
-- the mirror's three tables are in 5.4, 5.7 and 5.8
```

- Event `kind`s: `EPOCH_OPENED`, `OPENING`, `SIGNAL`, `RISK_CHECK`, `PROPOSED`, `ACCEPTED`, `REJECTED`,
  `DUPLICATE_IGNORED`, `FILLED`, `EXPIRED`, `POSITION_UPDATE`, `PERFORMANCE_UPDATE`, `ORDERS_FAILED`,
  `EPOCH_ENDED`, `PARITY`. Each event's `detail` is JSON.
- `PaperBook.dump()` returns every table's rows without the time columns (`created_at`, `updated_at`, `ts`, `at`,
  `opened_at`, `ended_at`, `sent_at`), for idempotency tests.

### 4.3 DECIDE in stage paper: from a committed decision to orders

The existing `decide` runs unchanged. In order:

1. **Before the decision.** The bot reads `view = stage_at(ledger, cfg, T)` and handles the kill switch (3.6). The
   stage acted is `view.acting`.
2. **The decision commits** with its record (3.3).
3. **The orders.** Right after the commit, when the acted stage is paper, the bot builds and records the orders.
   This is a separate `paper.db` transaction; the decision is never rolled back for the paper book's sake.
4. **The mirror** (section 5).
5. **The messages**: the paper versions, section 6.

**Which trades.** For each rule, the trades are exactly the decision's rule-book rows with action `buy` or `sell`.
These are the trades the shadow book books at that close (F2, F4).

- **A buy**: `traded_weight` = `target_weight` = `strategy_weight` = its target weight (0.05 for D09), `sell_all 0`.
- **A sell**: `traded_weight` = the weight it held going into T (its `night` weight in the decision's previous
  targets), `target_weight` = `strategy_weight` = 0, `sell_all 1`.
- **Each order** (`paper.trade_orders(rule_id, session, trades, equity_prev) -> list[Order]`, a pure function):
  - `client_order_id = broker.client_order_id(rule_id, "YYYY-MM-DD", "DECIDE", key)`, so
    `D09:2026-12-14:DECIDE:SNDK`;
  - `bot_id` = the rule id, `phase "DECIDE"`, `tif TIF.CLS`, `symbol` = key, and `ticker`;
  - `side`.
  - `ref_price` = the decision panel's last finite 30-minute bar close for the key on day d, over bars `0 ..
    decision_bars - 1`, which end by 15:30 (12:30). NaN when there is none.
  - `qty` (indicative shares only) = `traded_weight × equity_prev / ref_price`, NULL when `ref_price` is not a
    positive number.
  - `equity_prev` is the rule's latest paper mark before T: the opening mark on the first session.
  - `reason`: the decision's reason text.
- **Order size.** The order's real size is its `traded_weight`. `qty` is shown to people and used by the mirror; it
  never sizes a fill.

**Recording.** `PaperBook.record_orders(epoch, session, orders, checks) -> list[Order]` writes them all in one
transaction. `checks` maps each order id to its named pre-order checks, as computed by 4.4. For each order:

- When its id already exists, the existing row stays untouched and a `DUPLICATE_IGNORED` event is added.
- Otherwise it writes the events `SIGNAL`, `RISK_CHECK` (detail `{"checks": {name: bool}}`) and `PROPOSED`, then
  either:
  - `ACCEPTED`, with state `ACCEPTED`, when every check is true; or
  - `REJECTED`, with state `REJECTED` and `reason "failed pre-order check(s): <names>"`.

**When recording fails.** If recording raises, or any order ends REJECTED:

- an `ORDERS_FAILED` event is written (when the file can be written at all);
- an ERROR alert with cause `paper:orders` is sent;
- an incident with cause `paper:orders` is recorded;
- the automatic return with cause `paper_failure` happens (3.6);
- the mirror sends nothing;
- the DECIDE message carries the line in 6.1.

The decision itself stays DONE (B030).

### 4.4 The pre-order checks (MASTER-PROMPT section 12)

`paper.pre_order_checks(orders, *, is_session, paper_mode, acting_paper, epoch_open, fail_closed, suspended,
kill_switch, finished_in_window, targets_sum, tradable) -> dict[str, dict[str, bool]]` is a pure function. It
returns, per order id, these checks:

| Check | True when | Applies to |
|---|---|---|
| `session` | `is_session`: T is an exchange session | all |
| `paper_mode` | `paper_mode`: `qlab.config.EXECUTION_MODE == "paper"` | all |
| `stage` | `acting_paper and epoch_open` | all |
| `fresh` | `not fail_closed`: the decision did not fail closed on data | buys only; sells are always fresh |
| `not_suspended` | `not suspended`: no `suspended` flag | buys only |
| `tradable` | `tradable[key]`: on today's panel, in today's universe (`U == 1`), a positive official open, a finite positive `ref_price` | buys only; sells are always tradable |
| `capital` | `0 <= targets_sum <= 1 + 1e-9`: the night weights of the rule's book after the decision; no leverage, no shorts | all |
| `window` | `finished_in_window`: the decision's recorded `finished` time is at or before `DECIDE_LAST` | all |
| `kill_switch` | `not kill_switch`: the kill file is absent at recording | all |

Duplicates are handled by `record_orders` (idempotent), not as a check. The bot calls `paper.trade_orders` and
`paper.pre_order_checks` through the module, never through names bound at import, so tests can replace them.

The fund account's limits (1% daily loss, 5% portfolio drawdown) are not applied to D09: they belong to the fund
account, and applying them would change D09's trades against shadow. D09 keeps its own stop rules A to F, which
already act on the decision itself.

The simulator's order window is the decision's own window, up to 15:58 (12:58), the same window in which shadow books
a decision. The real 15:50 cutoff applies to the mirror. A decision that finishes after 15:50 already makes the
session not clean under rule E.

### 4.5 OPEN_BOOK

- **D09 never sells at the open (F2)**, and the promotion refuses any rule that would (3.4, check 5).
- **If an OPEN_BOOK sale is ever booked** while the previous session acted in paper:
  - the paper book books nothing for it;
  - one ERROR alert with cause `paper:open_sale` is sent, with the text in 6.7;
  - an incident is recorded.
- **What follows.** If session T acts in paper, its parity check finds a shadow fill without a paper order: a parity
  error, which sends the bot back to shadow. An `opg` order recorded at 09:50 would have been a late order, so this
  build does not record one.

### 4.6 CLOSE_BOOK in stage paper

The shadow CLOSE_BOOK runs unchanged and commits first, in both of its branches (no holdings, and the main branch).
Then, when the session's acted stage is paper, `PaperBook.book_close(epoch, session, *, bot_id, closes, on_panel,
equity, ret, cash_accrual, cost_frac, rates) -> dict` runs in its own transaction.

**Inputs.** All come from the shadow computation just made:
- `closes`: key → the close panel's `C[d, j]`, or NaN when it is not positive;
- `on_panel`: the close panel's keys;
- `equity`, `ret`, `cash_accrual` and `cost_frac`: the values the shadow mark of (T, rule, `rule`) gets. In the
  no-holdings branch these are `eq0 × (1 + c)`, 0, `c` and 0.
- `rates`: key → `StockBot._rate(key, T, price)`.

**What it does:**

1. It is **idempotent**: when a mark (epoch, T, bot_id) with `opening 0` exists, it returns the stored result.
2. **Fills each ACCEPTED order of T** (`price_source 'official close'`):
   - with `price = closes[key]`;
   - `notional = traded_weight × equity`;
   - `filled_qty = notional / price`;
   - `cost = notional × rate`;
   - `cost_rate = rate`;
   - `raw_price = price`;
   - `fill_price` = `price × (1 + rate)` for a buy, `price × (1 − rate)` for a sell;
   - `gap_qty = 0`;
   - state `FILLED`, written to `fills` with a `FILLED` event.

   An order whose key is not in `on_panel` ends `EXPIRED` with reason `not on today's close panel`. An order without
   a positive close ends `EXPIRED` with reason `no official close today`. Either way an `EXPIRED` event is written;
   both lead to a parity error (4.7).
3. **Expires older orders.** An ACCEPTED order of an earlier session found here (it should not exist) ends
   `EXPIRED` with reason `not filled at its own close`.
4. **Updates positions:**
   - a filled buy becomes a position (weight `target_weight`, shares `filled_qty`, entry_session T, entry_price
     `raw_price`);
   - a filled sell deletes its position;
   - every other position re-states its shares as `weight × equity / close` when its close is positive, and
     otherwise keeps them.

   One `POSITION_UPDATE` event per filled order, for the position it opened or closed. The re-stated holdings are
   covered by the session's `PERFORMANCE_UPDATE` event (step 5).
5. **Writes the session's snapshot.** It writes `positions_eod` for T (`close` NULL when there is none) and the mark
   for T:
   - `equity` = the equity passed in;
   - `positions_value` = Σ weight × equity;
   - `cash` = equity − positions_value;
   - `ret`, `cash_accrual`, `pnl` = equity_prev × (ret + cash_accrual), `cost_frac` and `held`;
   - `opening 0`.

   One `PERFORMANCE_UPDATE` event.
6. **Returns** `{"filled": [(ticker, side, price)], "expired": [(ticker, reason)], "equity": x, "held": n}`.

If `book_close` raises:
- CLOSE_BOOK stays DONE (the shadow book is booked);
- a WARNING alert with cause `paper:close_book` is sent, with the text in 6.7;
- the close message carries the paper_error line;
- CHECK tries once more (4.7).

After `book_close` (whether it succeeded or failed), the mirror reads its fills (5.6). Then the messages are posted
(6.2): the paper close message, and the portfolio message with the paper prefix.

### 4.7 CHECK in stage paper: parity, to the cent

The existing self-check runs unchanged. Then, for a session whose acted stage is paper, and before CHECK is set
DONE, these steps run:

1. **The paper booking.** If the paper mark (epoch, T, bot_id, `opening 0`) is missing, `book_close` is tried once
   with a fresh `provider.close_panel(self, T, keys, now)` and the stored shadow mark's values. A second failure is a
   parity error ("the paper book of T could not be written: ...").
2. **Parity.** `paper.parity(book, ledger, *, bot_id, epoch, session) -> dict` returns `{"ok": bool,
   "differences": [str], "rows": n}`. It writes one `parity` row per comparison and one `PARITY` event.
   - **Tolerances.** Money and prices must match within $0.005 (`MONEY_TOL`). Weights must match within 1e-12
     (`WEIGHT_TOL`).
   - **Shadow side** (from state.db, rule book):
     - trades: the `fills` rows of T, phases CLOSE_BOOK and OPEN_BOOK;
     - holdings: `targets(T)` with `night > 0`, and their entries from `entries(T)`;
     - equity: the mark of T.
   - **Paper side** (from paper.db, epoch and bot_id): the orders, fills, `positions_eod`, and the mark of T.

   | # | Item, field | Required |
   |---|---|---|
   | P1 | order, exists | every shadow fill row with a positive price has exactly one paper order with the expected id: `client_order_id(bot_id, T, "DECIDE", key)` for a CLOSE_BOOK fill, and `client_order_id(bot_id, T, "OPEN_BOOK", key)` for an OPEN_BOOK fill, which this build never creates |
   | P2 | order, state | that order is `FILLED`; any `EXPIRED` or `REJECTED` order is a difference |
   | P3 | fill, side and weight | same side; traded weight within 1e-12 |
   | P4 | fill, price | paper `price` equals the shadow price within $0.005 |
   | P5 | fill, value | paper `qty × price` equals shadow `shares × price` within $0.005 |
   | P6 | fill, cost | paper `cost` equals shadow `cost` within $0.005 |
   | P7 | order, stray | no paper order of T is `FILLED` without a matching shadow fill, and none is still `PROPOSED` or `ACCEPTED` |
   | P8 | position | the same set of keys as the shadow holdings; each weight within 1e-12; the same `entry_session`; `entry_price` equal within $0.005 to the shadow `fills` price of that key's buy on its entry session (CLOSE_BOOK) when that row exists |
   | P9 | mark | paper `equity` within $0.005 of the shadow mark; paper `cash` within $0.005 of shadow equity × (1 − Σ night weights) |

   A shadow fill row whose price is not a positive number is itself a difference, the missing-close edge.
   Each difference is one plain sentence that names the ticker, for example `SNDK: the paper fill price $89.84
   differs from the shadow price $89.83`. A P1 failure reads exactly
   `{ticker}: the shadow book {bought|sold} it at the {close|open} but the paper book has no order for it`.
3. **When parity fails:**
   - the session is not clean, through `_not_clean(T, "the paper book differed from the shadow book: <first three
     differences joined by '; '>")`;
   - one ERROR alert with cause `paper:parity` is sent (6.7);
   - an incident with cause `paper:parity` is recorded, with detail `{"differences": [...]}`;
   - the automatic return with cause `parity_error` happens (3.6).
4. **The mirror's second read** and reconciliation (5.6, 5.7).
5. **The record.** The CHECK detail gains `"paper": {"epoch": n, "parity_ok": bool, "differences": [... up to
   20]}` and `"mirror": {...}` (5.8).

A paper session whose DECIDE was SKIPPED, or failed closed with no trades, still gets P8 and P9: holdings are
carried.

### 4.8 The coin-flip control

The control twin stays booked in shadow only, in state.db as today. It has no paper orders, is never mirrored, and
its messages are unchanged. The reasons:

1. **It is a measuring stick, not a strategy.** No account would ever trade it, so orders for it would test nothing
   that the rule's own orders do not.
2. **The comparison stays like for like.** The rule's paper book equals its shadow book by construction, and parity
   proves it every night. So the rule's paper book and the shadow-booked control share the same arithmetic, costs and
   timing.
3. **Mirroring it would mix two books in one account.** It would put a second fully invested book of random stocks
   into the owner's Alpaca paper account, doubling the mirror's size, and the mirror would then have to keep the two
   books apart, for no new information.

### 4.9 The acted stage, end to end (one session T in stage paper)

| Phase | What happens |
|---|---|
| OPEN_BOOK | unchanged; an opening sale would be an alert, then a parity error (4.5) |
| DECIDE | the decision commits (as shadow); the paper orders are recorded; the mirror sends; then the paper messages |
| CLOSE_BOOK | the shadow book commits; the paper book fills; the mirror's first read; then the paper messages |
| REFRESH | unchanged |
| CHECK | the self-check as today; the paper booking retry; parity; the mirror's second read and reconciliation |

---

## 5. The Alpaca paper mirror

New module `qlab/stockbot/mirror.py`. It only uses `AlpacaPaper`: its constructor and guards, `account()`,
`positions()`, `submit()`, and its request method `_request()` for `/v2/clock` and the by-client-id lookup, which
re-checks the paper host on every call. It imports no HTTP library itself. It never calls
`AlpacaPaper.mirror_targets` or `cancel`.

### 5.1 The switch, the keys, and when it may act

- **The switch.** `config/stockbot.yaml` gets a new top-level block:

  ```yaml
  alpaca_paper_mirror:
    enabled: false        # D09's own switch; the fund side's execution.alpaca_paper is never read for this
    owner_words: null     # when enabled is true: the owner's yes, quoted, with its date
  ```

  `parse` accepts only `enabled` (a bool) and `owner_words`. It refuses `enabled: true` without a non-empty
  `owner_words` string, and it refuses unknown keys. The parsed values are `BotConfig.mirror_enabled: bool = False`
  and `BotConfig.mirror_owner_words: str | None = None`.
- **The keys.** `mirror.adapter_from_env(env=None, env_file=None, transport=None) -> AlpacaPaper | None` builds
  the adapter:
  1. It reads the environment (or the given `env` dict), then fills missing names from `env_file` through
     `alpaca_paper._read_env_file`.
  2. Without both keys it returns None.
  3. With them it returns `AlpacaPaper(key, secret, base_url=PAPER_URL, transport=transport,
     timeout=REQUEST_TIMEOUT)`. That constructor raises `AlpacaPaperError` for a key that does not start `PK`.
  4. When `PYTEST_CURRENT_TEST` is in the environment and `transport` is None, it returns None, a second fence
     against touching the network from tests.
- **Which adapter a bot uses.** `StockBot(..., *, mirror_adapter_factory=None, dry_run=False)` takes two new
  keyword-only arguments:
  - With `dry_run=True`, the mirror is the recording one (5.9). No factory is ever called and no key is ever read.
  - Otherwise a given `mirror_adapter_factory` (a function that takes no arguments) is used.
  - Otherwise, only when `paths.root` resolves to `BotPaths.live().root`, the default factory is used:
    `lambda: mirror.adapter_from_env(env_file=qlab.config.ROOT / ".env")`. It looks the function up through the
    module at call time, so tests can replace it. `mirror-check` builds its adapter the same way.
  - Otherwise there is no adapter.
- **When it may send.** All of these, checked in this order. The first one that fails ends the send step with its
  reason (5.4):
  1. the session's acted stage is paper, and its paper orders were all recorded and ACCEPTED;
  2. `cfg.mirror_enabled`;
  3. T is the New York date of the bot's own clock (`StockBot.time_now`, so a test's clock counts), and this is not
     a catch-up run;
  4. T is not an early-close day (A2);
  5. the fund side's switch is off: `mirror.fund_mirror_on(root=None) -> bool` reads `(root or qlab.config.ROOT)
     / "config" / "system.yaml"` at call time and returns `execution.alpaca_paper.enabled`. If it cannot read the
     file, it returns True, meaning on;
  6. the kill file is absent;
  7. the time is before `last_send_moment(T)`;
  8. the factory returns an adapter. None means "no keys". `AlpacaPaperError` means the guard refused: an ERROR.

### 5.2 The scale: fixed at 5, chosen now, before any mirror result

`SCALE = 5`, a code constant in `mirror.py`. It is not configurable. Changing it is a code change with the owner's
yes, never a reaction to results.

D09's book is $10,000, and each of its positions is 5% of the book, $500. An Alpaca paper account starts with
$100,000 (A6), and auction orders must be whole shares (A4). The table shows what whole shares cost at several
scales. It was computed on the 200 stocks of D09's December 2026 universe (`var/stockbot/top200_live.csv`) at their
2026-11-27 closes: median $215, 90th percentile $583, highest $3,399. These are price levels only, not a result of
D09 or of any mirror.

| Scale | $ per 5% position | names under one share | whole-share gap, median | mean | 90th percentile | fully invested book |
|---|---|---|---|---|---|---|
| 1 | 500 | 14.5% | 16.1% | 29.2% | 100% | $10,000 |
| 2 | 1,000 | 4.0% | 7.7% | 15.0% | 34.6% | $20,000 |
| **5** | **2,500** | **0.5%** | **3.7%** | **6.5%** | **14.5%** | **$50,000** |
| 8 | 4,000 | 0% | 1.9% | 3.5% | 8.4% | $80,000 |
| 10 | 5,000 | 0% | 1.7% | 3.1% | 7.1% | $100,000 |

Why 5:
- **Scales 1 and 2 drop too much.** At those sizes 14.5% and 4% of names round to zero shares, and the gaps hide the
  price checks.
- **Scale 10 cannot work without borrowing.** D09 is fully invested (F3), so at 10 the mirror would need the whole
  default account. It sells and buys in the same closing auction, so with no cash left its buys would need margin,
  and the mirror never borrows.
- **Scale 8 leaves too little room.** It would leave only $20,000 for the owner's other use and for the buy-before-
  sale overlap.
- **Scale 5 fits.** It uses half of a default account, leaves about $50,000 of cash, so a close's two buys (about
  $5,000) always fit without margin, and puts 199 of 200 names at one share or more.
- **The gaps are reported, never hidden.** MASTER-PROMPT 12 asks to keep the gap under 1% "or report it". Under 1%
  would need $25,000 to $50,000 per position at typical prices, a $0.5M to $1M account. The gap is therefore
  reported, order by order and in total.

The mirror sends no buy when the account's equity is under `EQUITY_FLOOR_FACTOR × SCALE × cfg.capital` = 1.2 × 5 ×
$10,000 = **$60,000** (5.4).

### 5.3 Ids and sizes

- **Ids.** `mirror.mirror_id(rule_id, session, key) -> str` = `f"qlab-{rule_id}-{session:%Y%m%d}-DECIDE-{key}"`.
  For example `qlab-D09-20261214-DECIDE-SNDK`. Every id must match `^[A-Za-z0-9._-]{1,48}$`; one that does not is
  never sent. The id is deterministic, so a rerun can never create a second order.
- **Buy size** = `floor(SCALE × traded_weight × equity_prev / ref_price + 1e-9)` whole shares. `exact_qty` keeps
  the value before rounding.
- **Sell size** = `min(floor(own × split_factor + 1e-9), floor(max(account_qty, 0)))`.
  - `own` is the shares the mirror bought in this epoch and still holds by its own records (5.5).
  - `split_factor` is the product of the decision panel's `split` ratios on the days after the mirror's first buy
    of the key, up to T, as `bot._split_since` computes it.
  - `account_qty` is the account's position in the ticker.

### 5.4 The send step, at DECIDE

`Mirror.send_for_decision(session, epoch, orders, *, equity_prev, split_factor, now_fn) -> dict` runs right after
the paper orders commit. `now_fn` is `StockBot.time_now`: the live clock on a live run, the clock a test sets, the
phase time on a replay. **No request starts at or after `last_send_moment(T)`**, and the time is read again before
every request.

`mirror.last_send_moment(session)` = `cal.session_close(session) - ALPACA_CLS_CUTOFF - SEND_MARGIN`. That is
15:49:30 on a full day, with `ALPACA_CLS_CUTOFF = 10 minutes` (A1) and `SEND_MARGIN = 30 seconds`. It is None on an
early-close day, which means nothing is sent. Whenever a reading of the time is at or after it, the step stops at
once: every intent not yet sent gets a `not_sent` row with `WHY_CUTOFF`.

- **Why the margin is 30 seconds.** D09's nine recorded live decisions finished between 15:47:31 and 15:49:10, and
  all of them leave time. Each request has a 5-second timeout (`REQUEST_TIMEOUT = 5.0` seconds; `requests` applies
  it to the connect and to each read). So the last request starts at 15:49:30 at the latest, ends by about
  15:49:40, and lands well before 15:50. The clock check below bounds any disagreement between this Mac's clock and
  Alpaca's.
- **The cutoff and the 7:00 pm rule.** MASTER-PROMPT's five-minute margin is impossible with a frozen decision at
  15:47 (section 12, C3). Because sends happen only inside the same session's DECIDE run, an order can never reach
  Alpaca after 7:00 pm and be queued for the next day (A1).

The sequence:

1. **The preconditions in 5.1.** No request is made when one fails.
   - When the session did not act in paper, or the switch is off, nothing is written to `mirror_orders`, and
     `mirror_health` gets `preconditions` ok with detail `off`.
   - When the paper orders were not all recorded (`WHY_ORDERS`), `preconditions` is not ok but sends no mirror
     alert, because the `paper:orders` alert already covers it.
   - When any later precondition fails, every order gets a `mirror_orders` row with status `not_sent` and the
     session-level reason, and `preconditions` is not ok. On an early-close day (`WHY_EARLY`) this is expected, so
     `preconditions` is recorded ok with the reason and no alert goes out.
2. **`GET /v2/clock`.** It requires `is_open` true. It requires `|timestamp − now| <= CLOCK_SKEW_LIMIT` (5 seconds).
   It requires `next_close`, converted to New York time, to equal `cal.session_close(T)` to the minute. A failure
   stops the step, with health `clock` not ok.
3. **`GET /v2/account`.** It requires `status == "ACTIVE"`, `trading_blocked` false and `account_blocked` false. A
   failure stops the step, with health `account` not ok. It keeps `cash` and `equity`, which may arrive as strings.
4. **`GET /v2/positions`** gives ticker → shares for the whole account.
5. **Unconfirmed holdings.** For each sell whose own holdings are unconfirmed (5.5), the step looks up the earlier
   buy row by client id (5.6) and updates it.
6. **The plan.** `plan(...)` decides each order (below).
7. **Sending, in plan order.** For each intent:
   - When `send` is false, a `not_sent` row is written with its reason.
   - When a row with this `client_order_id` already exists, it is skipped (`already sent`); this never writes a
     second row.
   - Otherwise the time is read; at or after `last_send_moment` this and every later intent get `not_sent` with the
     cutoff reason.
   - Otherwise a row with status `sending` is inserted and committed. Then `adapter.submit(MirrorOrder(ticker, side,
     qty, gap=exact_qty − qty, tif="cls", client_order_id=id))` is called, and the row is updated:
     - after an answer: status = the returned status, plus `broker_id` and `sent_at`;
     - when the error names `HTTP <code>`: status `rejected`, reason `Alpaca refused it (HTTP <code>)`;
     - any other error: status `unknown`, reason `no answer from Alpaca (<error>)`. An `unknown` order may or may
       not have reached Alpaca and is never sent again; the read in 5.6 finds out.

   `submit` posts `{"symbol": ticker, "qty": "<int>", "side": side, "type": "market", "time_in_force": "cls",
   "client_order_id": id}`. Each order is sent at most once, ever.
8. **Errors before sending.** A network or HTTP error in steps 2 to 4 stops the step. All orders get `not_sent` with
   the reason `the paper account could not be reached (<error>)`. The health check of the step that failed (`clock`
   or `account`; `account` also covers step 4) is not ok.

`mirror.plan(orders, *, equity_prev, own, unconfirmed, account_positions, account_cash, account_equity, capital,
split_factor) -> list[Intent]` is a pure function with no network.

`Intent` is a dataclass with these fields: `sim_order_id`, `client_order_id`, `key`, `ticker`, `side`, `qty` (int,
0 when not sent), `exact_qty`, `ref_price`, `send` (bool) and `why` (str, `""` when sending).

The intents come out sells first, then buys, each sorted by key. Each takes the first reason that applies:

- **For a sell:**
  1. `WHY_UNCONFIRMED` when the key is in `unconfirmed`.
  2. `WHY_NONE_HELD` when `own` is 0 or missing. This covers positions inherited from shadow, buys that were never
     sent, and buys that were not filled.
  3. `WHY_ACCOUNT_NONE` when the account holds less than one share.
  4. `WHY_ID` when the id breaks the pattern in 5.3.
  5. Otherwise it sends the size in 5.3.
- **For a buy:**
  1. `WHY_NO_PRICE` when `ref_price` is not a finite positive number.
  2. `WHY_SMALL_ACCOUNT` when `account_equity` is under the $60,000 floor.
  3. `WHY_SMALL` when the size is under one share.
  4. `WHY_CASH` when the cumulative `qty × ref_price × (1 + BUY_ALLOWANCE)` (`BUY_ALLOWANCE = 0.05`) over the buys
     planned so far would exceed `account_cash`. A later, smaller buy may still fit.
  5. `WHY_ID` when the id breaks the pattern in 5.3.
  6. Otherwise it sends.

The reason texts are in Appendix B.

The `mirror_orders` table, in paper.db:

```sql
CREATE TABLE IF NOT EXISTS mirror_orders (client_order_id TEXT PRIMARY KEY, sim_order_id TEXT NOT NULL,
    epoch INTEGER NOT NULL, bot_id TEXT NOT NULL, session TEXT NOT NULL, symbol TEXT NOT NULL, ticker TEXT NOT NULL,
    side TEXT NOT NULL, qty INTEGER NOT NULL, exact_qty REAL, ref_price REAL, status TEXT NOT NULL,
    why TEXT NOT NULL, broker_id TEXT, sent_at TEXT, filled_qty REAL, filled_avg_price REAL, official_close REAL,
    slippage_bps REAL, model_bps REAL, updated_at TEXT NOT NULL);
```

### 5.5 Never touching what it did not buy; never shorting; never borrowing

- **Own holdings.** These are per epoch, per bot, per key: Σ `filled_qty` of this epoch's buy rows minus Σ
  `filled_qty` of its sell rows. Only rows whose fills have been read count: statuses `filled`, `partially_filled`,
  `canceled` and `expired` with their `filled_qty`.
- **Unconfirmed.** A key is unconfirmed while any of its rows in the epoch is still `sending`, `unknown`, or any
  Alpaca status other than `filled`, `canceled`, `expired` or `rejected`.
- **Sells only what it bought.** A sell never exceeds own holdings (after splits) and never exceeds what the account
  holds, so it can never sell the owner's own shares or anyone else's, and can never go short.
- **Never borrows.** A buy must fit in the account's `cash`, not its buying power, with a 5% allowance for the
  auction's move.
- **Leaves the rest alone.** The mirror never cancels, replaces or closes anything, its own orders included. Unfilled
  `cls` orders are cancelled by Alpaca after the close (A1).
- **No same-day round trips.** D09 never sells a stock at the close it bought it (F2, F3), so the mirror makes none.

### 5.6 Reading fills (CLOSE_BOOK, then CHECK)

`Mirror.sync(session, epoch, *, official, model_bps) -> dict` runs after `book_close` at CLOSE_BOOK and again at
CHECK. It runs whenever the session has `mirror_orders` rows that are not final. It reads only, so it runs even if
the switch was turned off since, but never in a dry run.

For each such row it calls `GET /v2/orders:by_client_order_id` through the adapter's request method and updates
`status`, `filled_qty` and `filled_avg_price`. Then it computes three fields, for rows with `filled_qty > 0`:

- **`official_close`**: the paper order's `raw_price` when that order is FILLED.
- **`slippage_bps`** = `slippage_bps(side, filled_avg_price, official_close)`, where
  `mirror.slippage_bps(side, price, official)` is `(price / official − 1) × 1e4` for a buy and `(1 − price /
  official) × 1e4` for a sell. A positive number is worse for the book.
- **`model_bps`**: the paper order's `cost_rate × 1e4`, the shadow model's cost per side.

The report gives, per order:
- filled shares against sent shares, which shows partial fills;
- the average fill price against the official close, in bp and against the model;
- for each sent buy, the whole-share gap, `exact_qty − qty`.

It also gives one total line. These are Alpaca's simulated fills at its quote near the close (A3), so the report
labels them a rough check. They are never the book and never a verdict.

Fills that are not final at CHECK are a WARNING with cause `mirror:fills`. Partial and unfilled orders are reported
(A6 says they are expected), not warned about.

### 5.7 Reconciliation (CHECK)

`Mirror.reconcile(session, epoch, *, book_shares) -> dict`, where `book_shares` is key → the paper position's
shares. It runs at CHECK of a paper session when the switch is on, or when the mirror holds anything in this epoch;
otherwise it makes no request. It reads `GET /v2/positions` and writes one row per ticker that the mirror holds by
its own records or the book holds.

```sql
CREATE TABLE IF NOT EXISTS mirror_recon (session TEXT NOT NULL, ticker TEXT NOT NULL, mirror_qty REAL,
    account_qty REAL, book_scaled_qty REAL, note TEXT NOT NULL, PRIMARY KEY (session, ticker));
```

Notes, exactly:
- `matches`;
- `the account holds fewer shares than the mirror bought` (a WARNING with cause `mirror:recon`);
- `the account holds more than the mirror bought; the rest is not the mirror's and is left alone`;
- `the book holds it but the mirror does not (bought before the mirror started, too small, not sent, or not
  filled)`;
- `the mirror still holds it but the book sold it on <date>`.

`book_scaled_qty` = `SCALE × book shares`. These differences are reported, never raised as errors, and never touch
the clean count.

### 5.8 Mirror health and alerts

```sql
CREATE TABLE IF NOT EXISTS mirror_health (session TEXT NOT NULL, check_name TEXT NOT NULL, ok INTEGER NOT NULL,
    detail TEXT NOT NULL, at TEXT NOT NULL, PRIMARY KEY (session, check_name));
```

- **The checks**: `preconditions`, `clock`, `account`, `send`, `fills` and `recon`.
  - `send` is not ok when any intent went unsent for a reason other than `WHY_SMALL`, `WHY_NONE_HELD`,
    `WHY_ACCOUNT_NONE` or `already sent`.
  - A session is "without a mirror warning" when every row for it is ok.
- **Alerts.** Every not-ok check sends one WARNING with cause `mirror:<check>` per session, except
  `WHY_ORDERS` (5.4). A guard refusal (`AlpacaPaperError` from the constructor) sends an ERROR with cause
  `mirror:guard` instead.
- **Never the clean count.** Nothing in this section writes the `sessions` table.
- **The record.** CHECK's detail gains `"mirror": {"health": {check: ok}, "sent": n, "filled_full": n, "partial":
  n, "unfilled": n, "not_sent": n}`.

### 5.9 Dry runs, replays and tests never send

- A bot built with `dry_run=True` (`run-phase --dry-run`, `replay`) uses `RecordingMirror`. It has the same
  interface and plans with the same `plan()`, assuming a paper account with $100,000 of cash and equity that holds
  only what the copied `mirror_orders` say. It writes `not_sent` rows with `why` `dry run` into the copy, and
  produces the "would send" lines (6.1).
- It never calls a factory, never reads a key, and never constructs `AlpacaPaper`.
- Its `sync` and `reconcile` do nothing.
- Tests: R4, and every new test module installs the network tripwire (section 9).

---

## 6. Messages (exact text)

General rules:
- `messages.PREFIX = "Stock bot [SHADOW]"` stays. The new `messages.PREFIX_PAPER = "Stock bot [PAPER]"` is used for
  every message about a session whose acted stage is paper. Before that session's DECIDE, the stage at the session
  decides. Stage-change messages use the stage the bot is in after the change.
- The notifier still adds `[PAPER] <severity>:` and the paper footer.
- `UNPROVEN` lines are added by `_with_labels` as today.
- `alert`, `open_book`, `portfolio` and `weekly` gain a keyword-only `prefix=PREFIX` argument. Shadow output is
  byte-identical to today's.
- `_send_digest` removes either prefix from summary lines.
- Runner-level alerts (`runner._report`, `_alert_killed`) use the prefix of the stage at today, read best-effort, and
  fall back to `PREFIX`.
- Shadow messages keep their exact text; the fixed-text tests of `tests/test_stockbot.py` pass unchanged.

`_money(x)` is `$1,234.56` as today. Below, `{rules}` means the label lines that `_with_labels` appends.

How to read the templates: where a quoted template is wrapped across lines in this document, the break stands for
one space. The examples, which tests compare exactly, are given as Python literals in code blocks and are not
wrapped inside any string.

### 6.1 DECIDE (paper)

`messages.decide_paper(session, rule, buys, sells, held_after, fail_closed, rules, mirror_lines=None) -> (severity,
title, body)`. `buys` and `sells` are lists of `(ticker, reason)` pairs.

- Title: `f"{PREFIX_PAPER}: {rule.title}, orders for the close, {session}"`.
- Severity: `WARNING` when `fail_closed`, else `INFO`.
- Body lines, in this order:
  1. When `fail_closed`: `f"No new entries today: {fail_closed}."`
  2. When there are no buys and no sells: `f"No orders today. Holding {held_after} after the close."`
  3. Otherwise:
     - when there are buys, `f"Buy orders for the closing auction ({len(buys)}):"`, then
       `f"  {ticker}: {reason}"` for each buy;
     - when there are sells, `f"Sell orders for the closing auction ({len(sells)}):"`, then
       `f"  {ticker}: {reason}"` for each sell;
     - `f"Holding {held_after} after the close."`;
     - `"These orders are in the lab's own paper simulator and fill at the official close."`
  4. Each line of `mirror_lines`.
  5. Then `{rules}`.

Example 1: session `2026-11-25`, rule D09 with label `UNPROVEN (failed the final: t of at least 3)` (the rules of
`_config(("D08", "D09"))` in the existing tests), buys `[("GEV", "fell most against its sector over trading
hours")]`, sells `[("CRWD", "its holding period ended")]`, held 20, no fail_closed, mirror_lines
`["Alpaca paper mirror: off."]`. The result is:

```python
severity == "INFO"
title == "Stock bot [PAPER]: D09 UNPROVEN (failed the final: t of at least 3), orders for the close, 2026-11-25"
body == ("Buy orders for the closing auction (1):\n"
         "  GEV: fell most against its sector over trading hours\n"
         "Sell orders for the closing auction (1):\n"
         "  CRWD: its holding period ended\n"
         "Holding 20 after the close.\n"
         "These orders are in the lab's own paper simulator and fill at the official close.\n"
         "Alpaca paper mirror: off.\n"
         "\n"
         "D09 is UNPROVEN (failed the final: t of at least 3).")
```

Example 2: the same rule and rules, no buys or sells, held 19, fail_closed `"the sector fund XLE has no bar or open
today"`, mirror_lines `["Alpaca paper mirror: off."]`:

```python
severity == "WARNING"
body == ("No new entries today: the sector fund XLE has no bar or open today.\n"
         "No orders today. Holding 19 after the close.\n"
         "Alpaca paper mirror: off.\n"
         "\n"
         "D09 is UNPROVEN (failed the final: t of at least 3).")
```

`messages.mirror_decide_lines(report) -> list[str]`, where `report` is the dict `send_for_decision` returns:
- off: `["Alpaca paper mirror: off."]`;
- on with no orders: `["Alpaca paper mirror: nothing to send."]`;
- stopped before sending: `[f"Alpaca paper mirror: nothing sent ({why}). The lab's own paper book is not
  affected."]`;
- otherwise, first `f"Alpaca paper mirror: sent {n} closing-auction order(s) to the Alpaca paper account, at
  {SCALE} times this book's size in whole shares: {list}."`. When n is 0 the first line is `"Alpaca paper mirror:
  sent nothing."` instead. `{list}` is `", ".join(f"{side} {qty} {ticker}")` in send order. Then one line
  `f"  not sent: {side} {ticker} ({why})"` per unsent intent, in plan order.
- dry run, switch on: `f"Alpaca paper mirror (dry run, nothing sent; assuming a paper account with $100,000 of cash
  holding only what the mirror bought): would send {list or 'nothing'}."`, followed by the not-sent lines;
- dry run, switch off: `f"Alpaca paper mirror: off (dry run: if it were on it would send {list or 'nothing'})."`
- the paper orders failed (4.3): `"The orders could not all be recorded in the lab's paper simulator: nothing was
  sent anywhere, and the paper stage ends after today (see the alert)."`

Example 3: sent sell 12 COIN and buy 26 SNDK; not sent buy AZO for `WHY_SMALL`; scale 5:

```python
lines == ["Alpaca paper mirror: sent 2 closing-auction order(s) to the Alpaca paper account, at 5 times this "
          "book's size in whole shares: sell 12 COIN, buy 26 SNDK.",
          "  not sent: buy AZO (less than one whole share at this size)"]
```

### 6.2 CLOSE_BOOK (paper)

`messages.close_book_paper(session, per_rule, rules, mirror_lines=None)`.

`per_rule` is the shadow `close_book` dict plus `"expired": [(ticker, reason)]` and `"paper_error": str | None`.

- Title: `f"{PREFIX_PAPER}: the close, {session}"`.
- Severity `INFO`.
- For each rule that has an entry, these lines:
  1. `f"{r.title}:"`
  2. when there are buys, `f"  orders filled at the close, bought {n}: {list}"`;
  3. when there are sells, `f"  orders filled at the close, sold {n}: {list}"`. In both, `{list}` is
     `_list([f"{t} {_money(p)}"])` as today;
  4. for each expired order, `f"  order not filled: {ticker} ({reason})"`;
  5. when there was no buy, sell or expired order, `"  no orders at the close"`;
  6. when `paper_error` is set, `f"  the paper book could not be updated ({paper_error}); it is tried again at the
     self-check"`;
  7. the existing `today ... coin-flip control ...` line, unchanged;
  8. the existing `holding ...` line, unchanged.
- Then the mirror lines, then `{rules}`.

Example 4: session `2026-11-25`, the rules of example 1, per_rule
`{"D09": {"bought": [("GEV", 600.0)], "sold": [("CRWD", 52.0)], "expired": [], "pnl": -12.5, "ret": -0.0025,
"equity": 4987.5, "control_pnl": 3.0, "control_ret": 0.0006, "control_equity": 5003.0, "held": ["GEV", "GOOG"],
"paper_error": None}}`, no mirror lines:

```python
title == "Stock bot [PAPER]: the close, 2026-11-25"
body == ("D09 UNPROVEN (failed the final: t of at least 3):\n"
         "  orders filled at the close, bought 1: GEV $600.00\n"
         "  orders filled at the close, sold 1: CRWD $52.00\n"
         "  today -12.50 dollars (-0.25%), equity $4,987.50; coin-flip control +3.00 (+0.06%), equity $5,003.00\n"
         "  holding 2: GEV, GOOG\n"
         "\n"
         "D09 is UNPROVEN (failed the final: t of at least 3).")
```

`messages.mirror_close_lines(rows, scale=SCALE) -> list[str]`, one entry per sent row. It returns nothing when no row
was sent.

1. The first line: `"Alpaca paper mirror, its fills (Alpaca fills paper closing orders at its own quote near the
   close, not at the auction price, so this is a rough check):"`
2. Then, per sent row:
   - filled > 0: `f"  {side} {ticker}: {filled:g} of {qty} at {_money(avg)}; official close {_money(close)}:
     {abs(r):.1f} bp {word}; the model charges {model:.1f} bp"`, plus `" (a partial fill)"` when filled < qty.
     Here `r = round(slippage_bps, 1)`, and `word` is `worse` when `r > 0`, `better` when `r < 0`, `level` when
     `r == 0`.
   - filled 0 with a final status: `f"  {side} {ticker}: not filled ({status})"`.
   - not final: `f"  {side} {ticker}: no fill reported yet (status {status}); checked again at the self-check"`.
3. When at least one buy was sent, the gap line: `f"  whole shares left {g:.2f} share(s) of {scale} times the book
   unbought (about {_money(v)} at the close)"`. Here `g` = Σ (exact_qty − qty) over sent buys, and `v` = Σ
   (exact_qty − qty) × official_close over those rows.

Example 5, rows:
- buy SNDK: qty 26, exact_qty 26.77, filled 26, avg 89.91, official close 89.83, slippage 8.906, model 2.3, status
  filled;
- buy LRCX: qty 6, exact_qty 6.40, filled 3, avg 150.10, official close 150.00, slippage 6.667, model 1.8, status
  canceled;
- sell COIN: qty 12, filled 0, status canceled.

```python
lines == ["Alpaca paper mirror, its fills (Alpaca fills paper closing orders at its own quote near the close, "
          "not at the auction price, so this is a rough check):",
          "  buy SNDK: 26 of 26 at $89.91; official close $89.83: 8.9 bp worse; the model charges 2.3 bp",
          "  buy LRCX: 3 of 6 at $150.10; official close $150.00: 6.7 bp worse; the model charges 1.8 bp "
          "(a partial fill)",
          "  sell COIN: not filled (canceled)",
          "  whole shares left 1.17 share(s) of 5 times the book unbought (about $129.17 at the close)"]
```

In the gap line, 1.17 = 0.77 + 0.40, and $129.17 = 0.77 × 89.83 + 0.40 × 150.00 = 69.1691 + 60.00 = 129.1691,
rounded to the cent.

### 6.3 Portfolio (paper)

`messages.portfolio(..., prefix=PREFIX_PAPER)`. The content is unchanged; only the title prefix differs.

### 6.4 The week (paper)

`messages.weekly(session, summary, rules, prefix=PREFIX_PAPER, paper=paper)`, where `paper` is
`{"since": "YYYY-MM-DD", "placed": n, "filled": n, "not_filled": n, "sessions": k, "matched": m, "mirror": None |
{...}}`.

- The self-check line ends `f"Clean sessions in a row: {n} (paper stage since {since})."` instead of
  `(ten are needed before paper).`
- Then the line `f"Paper orders this week: {placed} placed, {filled} filled, {not_filled} not filled; the paper book
  matched the shadow book on {matched} of {sessions} session(s)."`
- Then the mirror line. It is `"Alpaca paper mirror this week: off."` when off. Otherwise it is
  `f"Alpaca paper mirror this week: {sent} order(s) sent, {full} filled in full, {partial} partly, {unfilled} not
  filled, {not_sent} not sent; median gap to the official close {median:+.1f} bp against the model's {model:.1f}
  bp; sessions with a mirror warning: {w} of {sessions}."` The median gap is over filled rows; with none, the clause
  reads `no fill to measure`.

### 6.5 Status

The status lines are in 3.7.

### 6.6 Stage changes

`messages.stage_change(kind, *, rule_ids, effective, words=None, counts=None, opening=None, differences=None,
mirror_holdings=None, rules) -> (severity, title, body)`. In the titles, `{ids}` is `", ".join(rule_ids)`.

- **`promoted`** (INFO): title `f"{PREFIX_PAPER}: {ids} moves to the paper stage from {E}"`; body
  `f"From the decision of {E} on, {ids}'s closing trades become orders in the lab's own paper simulator
  (var/stockbot/paper.db) and fill at the official close, exactly as the shadow book books them; a nightly check
  proves the two books equal to the cent.\nWhy now: {n} clean sessions in a row ({clean} of {sessions} in all), not
  suspended; the owner said: \"{words}\".\nThe book carries over: {k} position(s), equity {_money(eq)} at the close
  of {L}.\nThe Alpaca paper mirror is off; turning it on needs its own yes.\nTo stop: `qlab stockbot back-to-shadow
  --owner-yes`."`, then `{rules}`.
- **`owner`** (INFO): title `f"{PREFIX}: {ids} is back in shadow from {E}"`; body `f"On the owner's word
  (\"{words}\"), the paper stage ends: from the decision of {E} on, no orders, only decisions and would-be fills,
  as before."`, plus the holdings sentence, then `{rules}`. When there are no words, the sentence starts
  `"On the owner's word, the paper stage ends..."`.
- **`kill_switch`** (WARNING): title `f"{PREFIX}: {ids} is back in shadow from {E}: the kill switch is on"`; body
  `f"The kill switch file ({path}) was there at the decision of {E}, so no order was placed and the paper stage
  ended. The shadow book goes on as before; nothing was sold because of it. A return to paper needs ten clean
  sessions in a row and the owner's yes."`, plus the holdings sentence.
- **`parity_error`** (ERROR): title `f"{PREFIX}: {ids} is back in shadow from {E}: the paper book differed from the
  shadow book"`; body `f"The nightly check of {T} found: {first three differences}. That is a bug in the paper path
  or its data, so the paper stage ended and {T} does not count as clean. A return to paper needs a fix, ten clean
  sessions in a row and the owner's yes."`, plus the holdings sentence.
- **`paper_failure`** (ERROR): title `f"{PREFIX}: {ids} is back in shadow from {E}: its paper orders could not be
  placed"`; body like `parity_error`, with `f"The orders of {T} could not all be recorded ({reason})."` in place of
  the first sentence.
- **The holdings sentence**, added only when the mirror holds anything: `f" The Alpaca paper account still holds
  what the mirror bought: {TICKER qty, ...}. It stays there until the owner closes it in Alpaca's dashboard; the bot
  sends nothing more."`

### 6.7 Alerts (through `bot.alert`, once per cause per session)

| Cause | Severity | `what` (title after the prefix) | Body |
|---|---|---|---|
| `stage:problem` | ERROR | `the stage record has a problem on {T}` | `{problems}. The bot acts in shadow (no orders) until this is fixed, and {T} does not count as clean. The stage is set only by qlab stockbot promote-to-paper --owner-yes and back-to-shadow --owner-yes; config/stockbot.yaml must say stage: shadow.` |
| `paper:orders` | ERROR | `paper orders not placed on {T}` | `{reason}. Nothing was sent to Alpaca. The decision itself stands in the shadow book; the paper stage ends from {E}.` |
| `paper:close_book` | WARNING | `the paper book of {T} could not be updated` | `{error}. The shadow book is booked as usual; the paper book is tried again at the self-check.` |
| `paper:parity` | ERROR | `the paper book differed from the shadow book on {T}` | `{differences, first five}. {T} does not count as clean; the paper stage ends from {E}.` |
| `paper:open_sale` | ERROR | `an opening sale in stage paper on {T}` | `{tickers}. D09 never sells at the open and this build places closing-auction orders only; the paper book did not book it and the self-check will report it.` |
| `mirror:<check>` | WARNING | `Alpaca paper mirror: {check} on {T}` | `{detail}. The lab's own paper book is not affected; the session still counts as clean if nothing else went wrong.` |
| `mirror:guard` | ERROR | `Alpaca paper mirror refused its keys or address on {T}` | `{error}. Nothing was sent. Only a paper key (PK...) and https://paper-api.alpaca.markets are ever used; check what ops/set-secret.sh stored.` |

---

## 7. Commands

`qlab stockbot ACTION [ARG] [options]`. `register` gains the actions `back-to-shadow` and `mirror-check`, and the
options `--owner-words TEXT`, `--stage {shadow,paper}`, `--as-of HH:MM`, `--ledger PATH` and `--compare`. Their
argparse destinations are `owner_words`, `stage`, `as_of`, `ledger` and `compare`. `cmd_stockbot` reads every new
option with `getattr(args, name, default)`, so the existing tests' namespaces still work (F10).

### 7.1 `promote-to-paper [--owner-yes --owner-words TEXT]`

- Without `--owner-yes` it prints `promotion_check(...)`'s text and exits 1.
- With `--owner-yes` but no words, it prints `refused: quote the owner's words with --owner-words` and exits 1.
- With both, it runs under `bot_lock` with the live notifier and calls `promote_to_paper`.
  - Refused: it prints the refusal and exits 1.
  - Recorded: it prints the promotion message body and `recorded: stage event {id}, paper stage {id}, effective
    {E}`, and exits 0.

### 7.2 `back-to-shadow --owner-yes [--owner-words TEXT]`

- Without `--owner-yes` it prints `refused: pass --owner-yes only when the owner has said to stop the paper stage`
  and exits 1.
- Otherwise it runs under `bot_lock` with the live notifier and prints the message or `already in shadow`. Exit 0.

### 7.3 `mirror-check`

This reads only; it never sends an order. Run it only with the owner's yes, as part of turning the mirror on. It
prints the lines below, with numbers and states filled in, and exits 0 when the account is reachable, `ACTIVE`, not
blocked and at least $60,000 in equity. Otherwise it exits 1.

```
Alpaca paper mirror check (reads only; sends nothing)
switch: off in config/stockbot.yaml
stage: shadow
keys: found (values never shown)
endpoint: https://paper-api.alpaca.markets (the paper host; nothing else is ever called)
clock: market open, next close 2026-12-14 16:00 New York; this Mac's clock is 0.4 s from Alpaca's
account: status ACTIVE, trading allowed, equity $100,000.00, cash $100,000.00
fit: at 5 times the D09 book the account needs equity of at least $60,000.00: OK
positions the mirror bought: none
other positions in the account (never touched): 0
```

### 7.4 `run-phase PHASE [--dry-run] [--stage paper] [--as-of HH:MM] [--ledger PATH]`

- **Options without `--dry-run`.** `--stage`, `--as-of` and `--ledger` are refused without it: `refused: --stage,
  --as-of and --ledger work only with --dry-run`, exit 2. Without the new options the behaviour is unchanged.
- **`--ledger PATH`.** The dry-run copy uses a copy of PATH as `state.db` instead of the live ledger. If a file named
  `stockbot-paper.db` lies beside PATH (the backup layout), it is copied as `paper.db`. The live `paper.db` is
  copied otherwise. Everything is still copied and the copy is removed afterwards. The live files are only read.
- **`--stage paper`.** If the copy is not already in paper, the bot calls
  `seed_paper_stage(bot, today, "dry_run")` on the copy (below).
- **`--as-of HH:MM`.** The bot's clock reads today at HH:MM New York and runs forward in real time. It is allowed
  only when today is a session and the real time is after today's close, so every bar is already there.
- **The output.** Besides the messages, the dry run prints the paper orders recorded in the copy (id, side, ticker,
  weight, ref price, indicative shares) and the mirror's intents (id, side, qty, reason). It builds the bot with
  `dry_run=True`, so nothing is ever sent.

`seed_paper_stage(bot, session, cause)`, in `bot.py`, prepares a copy:
- It refuses to run when `bot.paths.root` is the live root, raising `RuntimeError("never on the live ledger")`.
- It records a stage event: `to_stage 'paper'`, `cause` `replay` or `dry_run`, `owner_yes 0`, `owner_words ''`,
  effective `session`.
- It opens the epoch from the copy's current book, as 3.4 does. With no mark yet, the opening equity is `capital ×
  capital_fraction`, with no positions.

### 7.5 `replay YYYY-MM-DD [--stage paper] [--compare] [--ledger PATH]`

- **Without `--ledger`.** As today: the research caches, a fresh sandbox, starting flat. With `--stage paper`, it
  seeds the stage at the session (cause `replay`).
- **With `--ledger PATH`.** PATH is a copy of `state.db` as it stood before the session, such as the daily backup of
  the evening before. The sandbox gets a copy of PATH, a clone of `BotPaths.live().cache` (`cp -cR`, as
  `dry_run_root` does) and `top200_live.csv`. The new `StoredProvider` replays the session from stored data only.
- **`--compare`.** It runs the session twice, in shadow and in paper, in two sandboxes from the same inputs. It
  prints `decisions: identical` or the differences, comparing the state.db tables `targets`, `decisions`, `fills`,
  `positions`, `marks` and `sessions` for the session. It prints `books: paper equals shadow (parity matched)` or
  the differences. With `--ledger`, when the live ledger (opened read-only) has the session, it also prints whether
  the replayed rule book and picks equal the live decision's. It exits 0 when everything matches, 1 otherwise.
- **Nothing is sent.** Replays always build the bot with `dry_run=True`. `replay(session, cfg, root, notifier,
  provider=None, stage="shadow")` gains the `stage` keyword.

`StoredProvider(AlpacaProvider)`, in `bot.py`, has `replay = True`. Its `get` raises `feed.FeedError("the stored
replay never downloads")`.

| Method | What it does |
|---|---|
| `decision_panel` | `check_panel(bot, T, exact=True)`: the very bars, opens and declared actions the decision kept. Its report is `{"errors": [], "key_errors": 0, "fund_errors": 0, "action_errors": 0, "keys_asked": len(inputs["keys"]), "unknown_actions": len(inputs["unknown"]), "open_from_first_bar": inputs["open_from_first_bar"]}` |
| `opens` | from `bot.cache.opens(T)` |
| `close_panel` | builds from the bot cache without downloading |
| `refresh` | `{"stored": 0, "source": "stored replay: nothing to download"}` |
| `half_spreads` | `{}` |
| `problems` | the calendar check only |

### 7.6 `status`

`status` prints the lines in 3.7.

---

## 8. Code map, backups and docs

New:
- `qlab/stockbot/stage.py` (3.2, 3.3);
- `qlab/stockbot/paper.py` (section 4);
- `qlab/stockbot/mirror.py` (section 5, Appendix B);
- the builder's own tests, `tests/test_stockbot_paper_build.py`;
- the tester's tests, `tests/test_stockbot_paper_spec.py`.

Changed:
- `qlab/stockbot/bot.py`:
  - `BotPaths`: a field `kill_file: Path | None = None`, a property `paper_db`, and `BotPaths.live()` setting
    `kill_file = qlab.config.VAR / "KILL"`;
  - `StockBot`: the keywords `mirror_adapter_factory` and `dry_run`; `stage_view(session=None)`;
    `promote_to_paper`; `back_to_shadow`; the paper hooks in `decide`, `skip_decide`, `_carry`, `open_book`,
    `close_book` and `check`; the prefix choice;
  - `PromotionRefused`, `promotion_check`, `seed_paper_stage`, `replay(stage=)`, `StoredProvider` and
    `format_status`.
  - The decision code itself is not changed.
- `qlab/stockbot/ledger.py`: `stage_events` in `SCHEMA`, and in `dump()`.
- `qlab/stockbot/config.py`: the `alpaca_paper_mirror` block (5.1), `BotConfig.mirror_enabled` and
  `BotConfig.mirror_owner_words`.
- `qlab/stockbot/messages.py` (section 6), `qlab/stockbot/cli.py` (section 7), and `qlab/stockbot/runner.py` (the
  prefix only).
- `qlab/stockbot/__init__.py` docstring: it now says that, in stage paper with the switch on, `mirror.py` reaches
  Alpaca's paper trading host through `AlpacaPaper`'s guards, and that nothing else in the package does.
- `config/stockbot.yaml`: the mirror block with `enabled: false`, plus a comment that `stage` stays `shadow` and the
  stage is in `var/stockbot/state.db`.
- `qlab/backup.py`: `OPTIONAL_LEDGERS["stockbot-paper.db"] = "var/stockbot/paper.db"`. It is copied and checked
  whenever it exists, its absence is recorded as `missing` without failing the run, and a copy that exists but fails
  its integrity check fails the run. The module docstring gets one line for it.
- `docs/STOCK-BOT.md`:
  - a new section "The paper stage" summarizing sections 3 to 5;
  - sections 1, 7, 8 and 9 updated, including the header's network sentence.
- `docs/BACKUPS.md`: the table row and the restore name mapping `stockbot-paper.db` → `var/stockbot/paper.db`.
- `OPERATIONS.md`:
  - promote; stop; the kill switch's effect on D09's paper stage; the mirror on and off;
  - `mirror-check`;
  - what to do after a parity error: read the alert, fix, wait for ten clean sessions, and ask the owner.

Logging: one line per paper step goes to the stock bot's log, for example `paper: 4 orders recorded for 2026-12-14
(paper stage 3)` and `mirror: sent 2, not sent 2 (...)`. No key ever appears.

---

## 9. Tests the blind tester writes

Put them in `tests/test_stockbot_paper_spec.py`.

**What you may import:**
- the public names in this document;
- `qlab.execution.alpaca_paper` (`AlpacaPaper`, `AlpacaPaperError`, `PAPER_URL`, `MirrorOrder`);
- `qlab.execution.broker` (`client_order_id`, `OrderState`);
- `qlab.stockbot.ledger.Ledger`. Its public methods include `set_phase`, `set_session`, `tx`, `put_mark`,
  `set_positions`, `put_targets`, `set_flag`, `get_flag`, `clean_counts`, `phase`, `targets`, `fills`, `messages`,
  `alerts`, `incidents`, `session_record` and `dump`;
- from `tests/test_stockbot.py`, the fixtures and helpers `research`, `costs`, `ten_days`, `_config`,
  `FakeNotifier` and `_run_days`, which existed before this build.

Tests that need the research caches skip when those caches are absent, as the existing tests do.

**Fixtures to build:**
- **Network tripwire** (autouse): monkeypatch `socket.socket.connect` and `requests.Session.request` to fail the
  test on any call.
- **`NY(text)`**: `pd.Timestamp(text, tz="America/New_York")`.
- **`cfg(mirror=False)`**: `qlab.stockbot.config.load(<repo>/config/stockbot.yaml)`, the real D09 entry with its
  sealed fingerprint. `_config(("D09",), unproven=())` has no fingerprint and so cannot be promoted. For the mirror
  on, use `dataclasses.replace(c, mirror_enabled=True, mirror_owner_words="yes (test)")`.
- **`B`**: a copy of `ten_days`'s `state.db` in `tmp`, with
  `bot = StockBot(cfg(), BotPaths(tmp, kill_file=tmp/"KILL"), FakeNotifier(), ReplayProvider(research),
  costs=costs)`, promoted with `bot.promote_to_paper("Yes, promote it (test)", now=NY("2026-11-18 18:00"))`. Its
  effective session is 2026-11-19 and its epoch is `e`. Run a session `T` as `_run_days(bot, [T])`, each phase at
  its time + 1 minute.
- **`A`**: the same copy, never promoted (shadow).
- **`FakeAlpaca`**: a transport callable `(method, url, headers=None, json=None, params=None, timeout=None)`. It
  records calls and returns objects with `status_code` and `.json()`. Default answers:
  - `GET /v2/clock` → `{"timestamp": <the test's clock, ISO>, "is_open": true, "next_close": "<T>T16:00:00-05:00",
    "next_open": "..."}`;
  - `GET /v2/account` → `{"status": "ACTIVE", "trading_blocked": false, "account_blocked": false, "cash":
    "100000", "equity": "100000"}`;
  - `GET /v2/positions` → `[]`;
  - `POST /v2/orders` → `{"id": "b-<n>", "status": "accepted"}`;
  - `GET /v2/orders:by_client_order_id` → per-id answers set by the test.
- **The factory**: `lambda: AlpacaPaper("PKTEST1", "s3cr3t", transport=fake)`.
- **The live clock**: set `bot.live_clock = lambda: NY(...)` before a mirror DECIDE.

### A. The stage

- **T1** An empty ledger with a shadow config gives `stage_at(..., "2026-11-19")` = (stage `shadow`, acting `shadow`,
  epoch None, problems `()`), and `verify` returns `[]`.
- **T2** Refusals. Run `promotion_check(bot, True, now)` on copies of `ten_days`, breaking one thing each time. Each
  result is `(False, text)` and `text` starts with the given words:
  - (a) 11-09 marked not clean → `refused: 7 clean session(s) in a row`;
  - (b) the flag `suspended` set → `refused: the bot is suspended`;
  - (c) a config with `stage: paper` → `refused: the stage record has a problem`;
  - (d) after a promotion → `refused: the bot is already in the paper stage`;
  - (e) `_config(("D06",), unproven=())` with its rule's fingerprint set by `dataclasses.replace` to
    `fingerprint.behaviour_sha(strategy, params)` → `refused: D06 sells at the open`;
  - (f) `_config(("D09",), unproven=())`, which has no fingerprint → `refused: D09's rule code is not sealed`. With
    the fingerprint set to `0000000000000000` → `... is CHANGED`;
  - (g) the mirror switch on → `refused: the Alpaca paper mirror is switched on`;
  - (h) the KILL file present → `refused: the kill switch is on`;
  - (i) 11-18's CHECK row deleted → `refused: 2026-11-18 CHECK is not done yet`;
  - (j) `now = NY("2026-11-19 15:32")` → `refused: the decision's run-up has started (15:32 New York)`;
  - (k) `owner_yes=False` → `refused: the owner's yes is needed`;
  - (l) (a) and (k) together give (a)'s text.
- **T3** Acceptance on `ten_days` at `NY("2026-11-18 18:00")`:
  - `promotion_check` returns `(True, text)` with text starting `ready: 10 clean sessions in a row`.
  - `promote_to_paper("Yes, promote it (test)", now)` returns `effective_session "2026-11-19"` and
    `last_booked_session "2026-11-18"`.
  - One `stage_events` row: `to_stage paper`, `cause owner`, `owner_yes 1`, the words exact, `clean_in_a_row 10`.
  - The flag `stage_head` equals `{"id": e, "sha": <row sha>}`.
  - `<tmp>/paper.db` exists with an `epochs` row `e` (`first_session 2026-11-19`, `opened_from 2026-11-18`).
  - Its positions equal the state.db rule-book positions: keys, weights within 1e-12, shares and entry_session
    exact, entry_price within $0.005.
  - An opening mark for 2026-11-18 with equity equal to the state.db mark within $0.005, and cash equal to
    equity × (1 − Σ weights) within $0.005.
  - `stage_at(..., 2026-11-18).stage == "shadow"` and `stage_at(..., 2026-11-19)` gives `paper` with epoch `e`.
  - The notifier got one message titled `Stock bot [PAPER]: D09 moves to the paper stage from 2026-11-19`.
  - `promote_to_paper("  ")` raises `PromotionRefused`.
- **T4** `effective_session`:
  - before_runup: at 2026-11-19 09:00 with no 11-19 DECIDE → 2026-11-19; at 15:31:59 → 2026-11-19; at 2026-11-18
    18:00, when 11-18 has a DECIDE → 2026-11-19; on Saturday 2026-11-21 at 10:00 → 2026-11-23.
  - The early-close day 2026-11-27, on `A` after running 2026-11-19 to 11-25 in shadow (fifteen clean, all
    booked): at 12:31:59 → 2026-11-27 and `promotion_check` is ready; at 12:32:00 it refuses with the run-up text
    of (j), naming `12:32`.
  - `before_runup=False` at 2026-11-19 15:50 with no 11-19 DECIDE → 2026-11-19; with a DECIDE record → 2026-11-20.
- **T5** `back_to_shadow` on `B` at `NY("2026-11-19 10:00")`:
  - effective 2026-11-19, `cause owner`, the words recorded;
  - the `epochs` row ends with `ended_from 2026-11-19` and `end_cause owner`;
  - `stage_at(2026-11-19).stage == "shadow"`;
  - a message titled `Stock bot [SHADOW]: D09 is back in shadow from 2026-11-19`.

  On a shadow ledger it returns `{"already": "shadow"}` and writes no row.
- **T6** Hand edit in the config. On a copy of `ten_days` with config `stage: paper` and no events, run 2026-11-19:
  - no `<tmp>/paper.db`;
  - the DECIDE detail has `"stage": "shadow"` and `stage_problems` naming `config/stockbot.yaml`;
  - `session_record(2026-11-19)["clean"]` is False, and a `why` starts `stage record problem`;
  - exactly one alert with cause `stage:problem` for 2026-11-19, even after `run_due` again at each phase time + 2
    minutes;
  - the state.db `targets`, `decisions`, `fills` and `marks` of 11-19 equal `A`'s.
- **T7** Hand edit in the ledger. Each on a fresh `B`, before running 2026-11-19:
  - (a) `UPDATE stage_events SET owner_words='changed'` → `verify` contains `the stage record was changed outside
    the bot (event e)`;
  - (b) `DELETE FROM flags WHERE name='stage_head'` → a "changed outside the bot" problem;
  - (c) inserting a second row (`to_stage shadow`, `sha 'x'`, `prev_sha 'x'`, other fields valid) → a problem.

  In each case 2026-11-19 then acts in shadow: no orders in paper.db for 11-19, one `stage:problem` alert, and the
  session not clean. Also (d): with `BotPaths.live` monkeypatched to the tmp root, a `seed_paper_stage` event there
  raises. A hand-inserted `replay` event gives `does not belong in the live ledger`.
- **T8** The kill switch. On `B`, run 2026-11-19, then create `tmp/KILL` and run 2026-11-20. Expect:
  - a stage event `to_stage shadow`, `cause kill_switch`, effective 2026-11-20, `owner_yes 0`;
  - no paper order with session 2026-11-20;
  - one WARNING message whose title contains `the kill switch is on`;
  - `session_record(2026-11-20)["clean"]` is True;
  - the epoch ended with `end_cause kill_switch`;
  - the CHECK of 11-19 has `paper.parity_ok` True.

### B. Paper decides exactly as shadow; reruns change nothing

- **T9** Run `A` and `B` over 2026-11-19, 11-20, 11-23, 11-24 and 11-25. Expect:
  - `Ledger.dump()` equal between them for `targets`, `decisions`, `fills`, `positions`, `marks`, `sessions` and
    `costs`;
  - each CHECK of `B` has `detail["paper"]["parity_ok"]` True;
  - for each session, the paper order ids equal `{client_order_id("D09", T, "DECIDE", key)}` over that session's
    state.db rule-book fill rows, and every one of those orders is FILLED;
  - the span includes at least one sell order, of a position inherited from shadow. ten_days' first picks fall due
    from 2026-11-19.
- **T10** (slow) The long replay. For D09 alone over 2026-07-01 to 2026-11-27, compare a shadow sandbox with a
  sandbox seeded by `seed_paper_stage(bot, "2026-07-01", "replay")`. The same equalities as T9 hold on every session,
  and every parity check passes.
- **T11** Idempotency. On `B` after T9, run every phase of every day again, and `run_due` at each phase time + 2
  minutes. The state.db dump (without `flags`) and `PaperBook.dump()` are unchanged, and no new message is sent.
- **T12** `record_orders`, called twice with the same orders, leaves one row per id and adds one
  `DUPLICATE_IGNORED` event per order.

### C. Orders, fills and checks

- **T13** On `B` at 2026-11-19, every order has:
  - `tif "cls"`, `phase "DECIDE"`, `bot_id "D09"`;
  - for buys: `traded_weight 0.05`, `target_weight 0.05`, `sell_all 0`;
  - for sells: `traded_weight` equal to the previous night weight, `target_weight 0`, `sell_all 1`;
  - `ref_price` equal to the last finite bar close up to the decision bars on
    `ReplayProvider(research).decision_panel(bot, T, None)[0]`;
  - `qty = traded_weight × opening equity / ref_price`, to a relative 1e-9.

  After CLOSE_BOOK each order is `FILLED`, with `raw_price` equal to the state.db fill price, `filled_qty ×
  raw_price` within $0.005 of shadow `shares × price`, and `cost` within $0.005. Each order's event kinds come in the
  order SIGNAL, RISK_CHECK, PROPOSED, ACCEPTED, FILLED, POSITION_UPDATE. There is one PERFORMANCE_UPDATE for
  (2026-11-19, D09).
- **T14** `pre_order_checks` with one buy and one sell:
  - `fail_closed=True`: the buy fails `fresh`, the sell passes everything;
  - `suspended=True`: the buy fails `not_suspended`;
  - `kill_switch=True`, `is_session=False`, `acting_paper=False` or `finished_in_window=False`: both fail;
  - `targets_sum=1.0000001`: both fail `capital`;
  - `tradable={buy_key: False}`: only the buy fails `tradable`.
- **T15** On `B`, monkeypatch `qlab.stockbot.paper.pre_order_checks` so the first buy of 2026-11-20 fails `tradable`.
  Then:
  - that order is `REJECTED` with a reason containing `tradable`, and the others are `ACCEPTED`;
  - an ERROR alert with cause `paper:orders`;
  - a stage event `cause paper_failure`, effective 2026-11-23;
  - the CHECK of 11-20 fails parity, and the session is not clean;
  - 2026-11-23 runs as shadow, with no paper orders and titles starting `Stock bot [SHADOW]`;
  - no second stage event.
- **T16** Monkeypatch `PaperBook.record_orders` to raise at 2026-11-20 on `B`. DECIDE is still DONE; the state.db of
  11-20 equals `A`'s; there are no orders for 11-20; there is an alert `paper:orders` and a `paper_failure` event;
  the CHECK finds a parity error; the session is not clean.
- **T17** With the flag `suspended` set before 2026-11-20's DECIDE on `B`, 11-20 has sell orders only, and parity is
  ok.
- **T18** Using the existing test's broken provider for missing 15:30 bars (`_Broken(research, "bars")`) on `B` at
  2026-11-20: no buy order, sell orders present, parity ok.
- **T19** Monkeypatch `PaperBook.book_close` to raise once, at CLOSE_BOOK of 11-19 on `B`. Then:
  - CLOSE_BOOK is DONE;
  - one WARNING with cause `paper:close_book`;
  - the close message contains `the paper book could not be updated`;
  - CHECK writes the paper mark, parity is ok and the session is clean.

  When it raises at both CLOSE_BOOK and CHECK: a parity error, not clean, and a `parity_error` event.
- **T20** `BotPaths(tmp).paper_db == tmp / "paper.db"`, and `BotPaths.live().paper_db ==
  qlab.config.VAR / "stockbot" / "paper.db"`. Build `B` with its root at `tmp/var/stockbot` and put a
  `tmp/var/paper.db` with known bytes beside it. After 2026-11-19 runs in paper, `tmp/var/paper.db`'s bytes are
  unchanged, and the orders are in `tmp/var/stockbot/paper.db`.

### D. Parity

- **T21** Planted differences. On a fresh `B`, run 2026-11-19's OPEN_BOOK, DECIDE, CLOSE_BOOK and REFRESH, plant one
  difference, then run CHECK. The plants:

  | Plant | Expected |
  |---|---|
  | (a) one `fills.price` + 0.01 | error |
  | (b) + 0.004 | ok |
  | (c) one `fills.qty` changed so qty × price moves by 0.006 | error |
  | (c) the same, moving it by 0.004 | ok |
  | (d) one `fills.cost` + 0.006 | error |
  | (e) one `positions_eod` row of 11-19 deleted | error |
  | (f) one `positions_eod.weight` + 1e-9 | error |
  | (g) `marks.equity` + 0.01 | error |
  | (g) `marks.cash` + 0.006 | error |
  | (h) an extra FILLED paper order and fill for a key shadow did not trade | error |
  | (i) a state.db `fills` row (`phase OPEN_BOOK`, book `rule`, side `sell`, price 10.0) added for a held key | error; a difference names that ticker and contains `has no order for it` |

  For every error:
  - CHECK is DONE with `detail["paper"]["parity_ok"]` False;
  - `session_record(2026-11-19)["clean"]` is False;
  - exactly one alert with cause `paper:parity` for 11-19, and one incident with cause `paper:parity`;
  - a stage event `cause parity_error`, effective 2026-11-20;
  - running 2026-11-20 gives no paper order and titles starting `Stock bot [SHADOW]`.

  For every "ok": parity_ok True, the session clean, and no event.
- **T22** A missing close. Wrap the provider so that `close_panel` for 2026-11-20 returns NaN in `C` for one key
  traded that day. The paper order is `EXPIRED` (`no official close today`), the CHECK finds a parity error, and the
  bot goes back to shadow.

### E. The mirror (fake transport only)

- **T23** Static checks:
  - no `qlab/stockbot/*.py` contains `api.alpaca.markets` other than inside `paper-api.alpaca.markets`;
  - `qlab/stockbot/mirror.py` imports none of `requests`, `urllib`, `http.client`, `httpx` or `socket`;
  - `qlab/execution/alpaca_paper.py`, `broker.py` and `sim.py` are byte-identical to main 9b93c30 (use `git show`).
- **T24** `adapter_from_env`:
  - `env={}` → None;
  - `env={"ALPACA_PAPER_KEY_ID": "PKTEST1", "ALPACA_PAPER_SECRET_KEY": "s"}` with a transport → an `AlpacaPaper`
    whose `base_url == PAPER_URL`;
  - the same with `"AKLIVE"` → raises `AlpacaPaperError`;
  - a temporary `.env` file with fake PK keys, passed as `env_file`, with a transport → builds;
  - with the same keys and no transport, under pytest → None.
- **T25** On `B` with the switch off, a factory whose transport fails the test if called: no call at DECIDE,
  CLOSE_BOOK or CHECK, and the DECIDE message contains `Alpaca paper mirror: off.`
- **T26** On `A` with the switch on and the same factory: no call.
- **T27** A normal send. A new bot on `B`'s root with the switch on, the factory and the live clock at
  `NY("2026-11-19 15:48:00")`; run DECIDE. Expect:
  - calls in this order: `GET .../v2/clock`, `GET .../v2/account`, `GET .../v2/positions`, then one
    `POST .../v2/orders` per sent intent;
  - every URL starts with `https://paper-api.alpaca.markets/`;
  - each POST body is `{"symbol": ticker, "qty": str(q), "side": side, "type": "market", "time_in_force": "cls",
    "client_order_id": "qlab-D09-20261119-DECIDE-<key>"}`, with buys at
    `q = floor(5 × 0.05 × opening_equity / ref_price + 1e-9)`;
  - each inherited sell not sent, with `why` `the mirror holds none of it: it sells only what it bought`;
  - one `mirror_orders` row per intent;
  - the key and secret appear in no message, no log record (caplog), no paper.db or state.db value, and no
    exception text.
- **T28** The cutoff:
  - at `15:49:30.000`, no transport call at all; every row is `not_sent` with `why` containing `15:49:30`; one
    WARNING with cause `mirror:preconditions`; the session is clean;
  - at `15:49:29.900`, orders are sent;
  - with a clock that starts at 15:49:10 and adds 8 seconds per reading, no request starts at or after 15:49:30,
    and the rest are `not_sent` for the cutoff.
- **T29** On `B` after running 2026-11-19 to 11-25 in paper, take the early-close day 2026-11-27 with the switch on
  and the clock at 12:48. Expect no transport call, and a `why` containing `early-close day`.
- **T30** The clock check: Alpaca's `timestamp` 6 seconds off, `is_open` false, or `next_close`
  `"2026-11-19T13:00:00-05:00"` each mean no POST and `clock` health not ok. A timestamp 5 seconds off sends.
- **T31** The account check:
  - status `ACCOUNT_UPDATED`, or `trading_blocked` true, means no POST;
  - equity `"59999.99"` means no buy is sent (`why` names `equity`);
  - cash enough for the first planned buy only means the first is sent and the second is `not_sent` with
    `not enough cash in the paper account (the mirror never borrows)`.
- **T32** `plan()`. With `equity_prev = 9620.38`, `capital = 10000`, account cash and equity 100000 unless noted:
  - (a) a sell of X with own 16 and account X 26 → qty 16;
  - (b) own 16, account 12 → 12;
  - (c) own 16, account 0 or missing → not sent, `WHY_ACCOUNT_NONE`;
  - (d) own 0 → `WHY_NONE_HELD`;
  - (e) own 16, `split_factor {X: 2.0}`, account 40 → 32;
  - (f) a buy of weight 0.05 at ref 89.83 → qty 26, exact 26.7738 (±1e-4);
  - (g) a buy at ref 3399.2 → not sent, `WHY_SMALL`;
  - (h) a buy at ref NaN → `WHY_NO_PRICE`;
  - (i) the intents in order: sells by key, then buys by key;
  - (j) a buy of weight 0.05 at ref 89.83 for a key containing `/` → `WHY_ID`;
  - (k) a key in `unconfirmed` → `WHY_UNCONFIRMED`.
- **T33** Ids are idempotent. After T27, calling `send_for_decision` again for 11-19 with the same orders makes no
  POST. A hand-inserted row with status `sending` for an id stops that id being posted.
- **T34** Failures never touch the book. On `B` with the mirror on, use a transport that raises `ConnectionError` on
  every call. Then:
  - DECIDE is DONE, the paper orders are ACCEPTED, and the state.db of 11-19 equals `A`'s;
  - the health check `clock` is not ok, and there is one WARNING;
  - CLOSE_BOOK books the paper fills;
  - CHECK is DONE, parity is ok, and the session is clean.

  The same holds with HTTP 500 on every call. With HTTP 403 on POST only, the rows are `rejected` with `why`
  `Alpaca refused it (HTTP 403)`.
- **T35** Reading fills. The by-client-id answers:
  - buy A: `filled`, `filled_qty "26"`, `filled_avg_price "89.91"`. With the paper fill price at 89.83, expect
    `slippage_bps` ≈ 8.906 and a line containing `8.9 bp worse`. `model_bps` equals the paper order's
    `cost_rate × 1e4`.
  - buy B: `canceled` with filled 3 of 6 → `(a partial fill)`.
  - sell C: `canceled` with 0 → `not filled (canceled)`.

  A status still `new` at CHECK gives a WARNING with cause `mirror:fills`.
- **T36** Reconciliation. With own holdings `{A: 26}` and the account's A at 20: a row with note `the account holds
  fewer shares than the mirror bought` and a WARNING with cause `mirror:recon`. With A at 30: the note `the account
  holds more...` and no warning. The session is clean in both cases.
- **T37** The fund switch. `fund_mirror_on(tmp)` with `tmp/config/system.yaml` holding
  `execution: {alpaca_paper: {enabled: true}}` → True; holding `enabled: false` → False; missing or unreadable →
  True. With `qlab.stockbot.mirror.fund_mirror_on` monkeypatched to return True, a paper DECIDE with the mirror on
  makes no transport call, and its rows' `why` contains `the fund bots' Alpaca mirror`.
- **T38** Dry runs and replays send nothing.
  - The dry run. Monkeypatch `BotPaths.live` to a copy of `ten_days`, `clock.as_ny` to `NY("2026-11-19 17:00")`,
    `qlab.stockbot.bot.AlpacaProvider` to `lambda *a, **k: ReplayProvider(research)`,
    `qlab.stockbot.config.load` to the mirror-on config, and `qlab.stockbot.mirror.adapter_from_env` to fail the
    test if called. `cmd_stockbot(Namespace(action="run-phase", arg="DECIDE", dry_run=True, owner_yes=False,
    stage="paper", as_of="15:47", ledger=None))` returns 0, its output contains `would send`, the live copy's files
    are byte-identical, and there is no `paper.db` there.
  - The replay. `replay("2026-11-19", <mirror-on cfg>, tmp2, PrintNotifier(), ReplayProvider(research),
    stage="paper")` prints `would send`, and the factory is never called.
- **T39** Over T25 to T37, `session_record(T)["clean"]` is True wherever the only problem was the mirror.

### F. Messages and status

- **T40** Examples 1, 2 and 3 in 6.1 give exactly the values shown for `decide_paper` and `mirror_decide_lines`.
- **T41** Examples 4 and 5 in 6.2 give exactly the values shown for `close_book_paper` and `mirror_close_lines`.
- **T42** Call `weekly(session, summary, rules, prefix=PREFIX_PAPER, paper={"since": "2026-11-19", "placed": 10,
  "filled": 10, "not_filled": 0, "sessions": 5, "matched": 5, "mirror": None})` with
  `summary["clean"]["clean_in_a_row"] == 15`. Its body contains each of these lines:

  ```python
  "Clean sessions in a row: 15 (paper stage since 2026-11-19)."
  "Paper orders this week: 10 placed, 10 filled, 0 not filled; the paper book matched the shadow book on 5 of 5 session(s)."
  "Alpaca paper mirror this week: off."
  ```
- **T43** The titles from `stage_change` for every kind, exactly as in 6.6.
- **T44** Shadow text is unchanged. In T9's `A` no message title contains `[PAPER]`. In `B` every message stored
  for 2026-11-19 to 11-25 has a title starting `Stock bot [PAPER]`.
- **T45** `format_status`:
  - shadow: contains `stage SHADOW (PAPER: no orders)` and `Stage record: verified`;
  - `B` after 2026-11-19: contains `stage PAPER since 2026-11-19`, `paper stage <e>`, `Alpaca paper mirror: off`
    and `Paper book: equity $`;
  - with the config hand edit: contains `STAGE RECORD PROBLEM`.

### G. Commands

- **T46** `promote-to-paper`, with `BotPaths.live` monkeypatched to a copy of `ten_days` and the clock at
  `NY("2026-11-18 18:00")`:
  - without `--owner-yes` → exit 1 and `refused`;
  - `--owner-yes` without words → exit 1 and `quote the owner's words`;
  - both → exit 0 and `moves to the paper stage from 2026-11-19`.

  A namespace without the new attributes still works for `status` and `run-phase`.
- **T47** `back-to-shadow` without `--owner-yes` → exit 1. With it → exit 0 and `already in shadow` on a shadow
  ledger. `mirror-check` with a monkeypatched factory prints `keys: found (values never shown)` and `fit: ... OK`,
  makes no POST, and exits 0. With equity "50000" it exits 1.
- **T48** `run-phase DECIDE` with `--stage paper`, `--as-of` or `--ledger` but without `--dry-run` → exit 2 and
  `only with --dry-run`.

### H. Backups and the rest of the suite

- **T49** Build a lab root as `tests/test_backup.py`'s fixture does (tiny SQLite files at `var/lab.db`,
  `var/paper.db` and `var/stockbot/state.db`), under its own fixture name so it does not clash with
  `live_fixtures.lab`, plus a valid `var/stockbot/paper.db`:
  - `make_backup` copies it as `stockbot-paper.db` with `{"status": "ok", "integrity": "ok", "optional": True,
    ...}`;
  - without the file: status `missing` and manifest `ok` True;
  - with a corrupt file: manifest `ok` False, and `lab.db` is still copied.
- **T50** The whole suite passes (`.venv/bin/python -m pytest`) with no existing test file changed.

---

## 10. Acceptance, before merge

Run everything from `/Users/ishanv/coinflip-lab-paper` with `/Users/ishanv/coinflip-lab/.venv/bin/python`.

1. The full suite passes, and `qlab bank check` passes. Report the counts: collected, passed, skipped and new.
2. `git diff --stat 9b93c30 -- tests/` lists only the new test files.
3. `git diff 9b93c30 -- config/bots.yaml qlab/data/minute.py ops prompts qlab/optionsbot qlab/live qlab/execution
   qlab/stocks qlab/stockbot/clock.py qlab/stockbot/fingerprint.py qlab/stockbot/control.py
   qlab/stockbot/universe.py qlab/stockbot/feed.py config/system.yaml` is empty. So is the diff of the D09 rule entry in
   `config/stockbot.yaml`, from `id: D09` to `fingerprint`.
4. `qlab stockbot replay 2026-11-20 --compare` (research data) exits 0 and prints `decisions: identical` and
   `books: paper equals shadow (parity matched)`.
5. A replay of a recent session in stage paper, on copies. Pick the latest session S whose daily backup from the
   evening before exists, preferring one with a sale (D09 sells from 2026-12-14). Run
   `QLAB_HOME=/Users/ishanv/coinflip-lab ... -m qlab.cli stockbot replay S --stage paper --compare --ledger
   ~/coinflip-lab-backups/<the backup taken after S's previous session>/stockbot-state.db`. It must exit 0:
   decisions identical to each other and to the live decision of S, books identical, and nothing sent.
6. A dry-run DECIDE in stage paper prints the orders. After the close on a session day, run
   `QLAB_HOME=/Users/ishanv/coinflip-lab ... -m qlab.cli stockbot run-phase DECIDE --dry-run --stage paper --as-of
   15:47 --ledger ~/coinflip-lab-backups/<the day before>/stockbot-state.db`. The daily backup runs at 21:30
   Pacific, so the copy taken the evening before holds the book as it stood before today's session. The command
   prints the paper orders, the paper DECIDE message and the mirror's `would send` lines. Its picks equal that day's
   live decision, unless the data were revised after 15:47.
7. Steps 5 and 6 only read the live folder. They write only temporary copies and send nothing.
   - Before and after, record the sha256 of `/Users/ishanv/coinflip-lab/var/stockbot/state.db`. They must be equal
     when no live phase ran in between.
   - Never point `QLAB_HOME` at the live folder for anything else.
   - If the parent session prefers, steps 5 and 6 run right after the merge instead.
8. The docs in section 8 are updated, and an independent review reads the diff against this SPEC (the lab's practice
   for the stock bot and the options bot).

---

## 11. Non-goals (left out on purpose)

- Live trading, a live endpoint or live keys, in any form.
- Any change to D09's rule, params, fingerprint, panel or timing, and any tuning on paper results (CLAUDE.md rule 5).
- Paper orders or mirroring for the coin-flip control.
- Opening-auction (`opg`) orders, limit orders, intraday orders, fractional or notional mirror orders, and mirror
  orders on early-close days.
- Automatic selling of the mirror's holdings on back-to-shadow, on the switch turning off, or on the kill switch.
  Catch-up sales of exits the mirror missed are not made either: a missed window is never chased.
- Code for the PAPER-PROVEN verdict (40 trades, 60 sessions, the 5th percentile, the controls' 80th percentile). This
  build keeps the records it will need: orders, fills, parity and the mirror's reports.
- Reusing `SimBroker`, `mirror_targets`, `var/paper.db`, or the fund side's switch or risk limits.
- Any change to the fund bots, the options bot, `config/bots.yaml`, the data fence, launchd and `ops/`, or
  `prompts/`. That includes adding the stock bot's paper stage to the evening review, which is a `prompts/` change
  needing the owner's yes.
- New scheduled jobs, new dependencies, spending, and pushing.

---

## 12. Where the requirements, the code and the docs conflicted, and what this SPEC chose

- **C1** MASTER-PROMPT 12's local simulator is `sim.py`, which works in shares and cash (F5). It cannot equal the
  shadow book to the cent. Chosen: a D09 paper book that uses `broker.py`'s types, lifecycle and id format with the
  shadow arithmetic. `sim.py` is not used.
- **C2** MASTER-PROMPT 12 says the simulator "keeps cash, positions, average cost ... credits dividends". The paper
  book keeps cash, positions, entry price (which is D09's average cost) and equity, with dividends through
  total-return nights. Holdings are constant-weight, re-stated each close, because that is the backtest's convention
  and the only way to equal shadow. Share-level reality is shown by the mirror.
- **C3** MASTER-PROMPT 12 asks to "send orders at least five minutes before each cutoff". With a frozen decision at
  15:47 and Alpaca's cutoff at 15:50, that would mean never sending. Chosen: a 30-second margin, last send 15:49:30,
  5-second timeouts and a 5-second clock check. All nine recorded live finish times fit.
- **C4** MASTER-PROMPT 12 asks to scale orders "so the rounding gap stays under 1%". That needs a $0.5M to $1M
  account. Chosen: a fixed scale of 5 (median gap 3.7%), with every gap reported, which the same paragraph also asks
  for.
- **C5** MASTER-PROMPT 12 says to "measure slippage against the official prints, never against the paper broker's
  own fills". Alpaca paper fills closing orders at its quote, not the auction (forum staff, A3). Chosen: report the
  mirror's fills against the official close, labelled as a rough check. The paper book itself fills at the official
  close plus the model by construction.
- **C6** MASTER-PROMPT 11 wants control bots in paper. The brief allows the control to stay shadow-booked, and this
  SPEC chose that (4.8).
- **C7** MASTER-PROMPT 11's starting limits (1% daily loss, 5% portfolio drawdown) belong to the fund account.
  Applying them to D09 would change its trades against shadow (hard rule 2). D09 keeps its red-team stop rules A to
  F.
- **C8** The brief says to add the database to `backup.py`'s LEDGERS, and also that existing tests stay unchanged.
  A fourth required ledger breaks `tests/test_backup.py`: its fixture has three ledgers, and
  `test_the_source_ledgers_are_never_written` hashes every LEDGERS path. It would also fail every nightly backup
  before a promotion. Chosen: OPTIONAL_LEDGERS, as for the options bot. A damaged copy still fails the run.
- **C9** The brief asks for one source of truth, but `config/stockbot.yaml` has a `stage` key that STOCK-BOT.md
  calls the switch, and a test requires the real file to say `shadow` (F8). Chosen: the ledger is the source; the
  YAML key stays `shadow`, and any other value is a hand edit (fail closed, alert, not clean). The docs are updated.
- **C10** STOCK-BOT.md's header and `qlab/stockbot/__init__.py` say nothing in the package can reach a trading
  endpoint. That stops being true with the mirror. Chosen: both are updated to name `mirror.py` → `AlpacaPaper` as
  the only path, on the paper host only.
- **C11** The brief's promotion checks are ten clean in a row, not suspended, and the owner's yes. Added:
  - the stage record verified, and not already in paper;
  - the rules sealed, unchanged, and closing-only;
  - the mirror off at promotion, so the two yeses stay separate;
  - the kill switch off;
  - nothing waiting to be booked, and not inside the decision's run-up;
  - the owner's words quoted.
- **C12** The brief says the mirror "submits only after the simulator book is written". At DECIDE the simulator's
  book is its orders; the fills come at CLOSE_BOOK, after Alpaca's cutoff. Chosen: the mirror submits after the
  decision and the paper orders are committed.
- **C13** The brief says a parity error is an error and the session is not clean. Added: the bot also goes back to
  shadow by itself after a parity error, a failed paper write or the kill switch (fail closed). It never returns to
  paper by itself.
- **C14** OPERATIONS.md treats the kill switch as a pause: "no new entries; open positions are closed at the next
  auction", undone with `unkill`. For D09 in paper the kill switch instead ends the paper stage at the next decision
  and closes nothing, because a sale the rule did not decide would be a new decision. `unkill` does not restore
  paper. The fund side's behaviour is unchanged. OPERATIONS.md is updated.
- **C15** MASTER-PROMPT 12's pre-order check "the order window is still open". The simulator's window is the
  decision's own (to 15:58), as shadow books it. The real 15:50 cutoff applies to the mirror. Rule E already marks a
  decision that finishes after 15:50 as not clean.
- **C16** Two Alpaca facts could not be verified: the `cls` cutoff on early-close days, and what happens when a
  `client_order_id` is reused. Chosen: no mirror on early-close days; each id is sent at most once and looked up,
  never resent.
- **C17** The brief asks about OPEN_BOOK sales. D09 has none (F2). Chosen: the paper book books none, the promotion
  refuses rules that sell at the open, and one appearing in a paper session is an alert and then a parity error.
- **C18** The brief describes orders "in the lifecycle of broker.py". The simulator has no auction that could reject
  or partly fill an order. So orders are never PARTIAL. REJECTED happens only through a failed pre-order check,
  which ends the paper stage. EXPIRED happens only for a missing official close, which is a parity error.
- **C19** For a missing official close, the shadow ledger's convention (a NaN-price fill row, a held weight the
  engine cannot trade) cannot be followed by orders. Chosen: a parity error, so the bot goes back to shadow and the
  owner reviews. It has never happened in D09's live sessions.

---

## 13. What waits for the owner after the build (not part of this build)

1. **Promotion.** It needs his yes, relayed with his words:
   `qlab stockbot promote-to-paper --owner-yes --owner-words "<his words, date>"`, between sessions.
2. **The Alpaca mirror.** It needs a separate yes, after the promotion. The steps:
   1. `qlab stockbot mirror-check` confirms his paper account is ACTIVE with at least $60,000 of equity.
   2. Set `alpaca_paper_mirror: {enabled: true, owner_words: "<his words, date>"}` in a commit.
   3. The mirror starts at the next DECIDE. It holds nothing at first and builds to about 20 positions over 10
      sessions. It never sells the positions D09 bought before it started.
3. **The account.** The mirror leaves his own positions in that account alone. The fund side's mirror
   (`execution.alpaca_paper.enabled`) must never be switched on while D09's mirror holds shares, because it treats
   the whole account as its own (F6). D09's mirror refuses to send while that switch is on.
4. **Stopping.** `qlab stockbot back-to-shadow --owner-yes` stops orders from the next decision. What the mirror
   bought stays in his Alpaca paper account until he closes it there.

---

## Appendix A. Constants

| Name | Value | Where |
|---|---|---|
| `stage.MIN_CLEAN` | 10 | 3.4 |
| `paper.MONEY_TOL` | 0.005 (dollars; also prices) | 4.7 |
| `paper.WEIGHT_TOL` | 1e-12 | 4.7 |
| `mirror.SCALE` | 5 | 5.2 |
| `mirror.EQUITY_FLOOR_FACTOR` | 1.2 (× SCALE × capital = $60,000) | 5.2, 5.4 |
| `mirror.ALPACA_CLS_CUTOFF` | 10 minutes before the close (15:50 on a full day) | 5.4, A1 |
| `mirror.SEND_MARGIN` | 30 seconds (last send 15:49:30) | 5.4 |
| `mirror.REQUEST_TIMEOUT` | 5.0 seconds | 5.4 |
| `mirror.CLOCK_SKEW_LIMIT` | 5 seconds | 5.4 |
| `mirror.BUY_ALLOWANCE` | 0.05 | 5.4 |
| `mirror.ID_PATTERN` | `^[A-Za-z0-9._-]{1,48}$` | 5.3 |
| `mirror.FINAL_STATUSES` | `("filled", "canceled", "expired", "rejected")` | 5.5, 5.6 |
| `mirror.ACCOUNT_STATUS_OK` | `"ACTIVE"` | 5.4 |

## Appendix B. The mirror's reason texts (exact)

| Name | Text |
|---|---|
| `WHY_SMALL` | `less than one whole share at this size` |
| `WHY_NONE_HELD` | `the mirror holds none of it: it sells only what it bought` |
| `WHY_ACCOUNT_NONE` | `the paper account holds none of it` |
| `WHY_UNCONFIRMED` | `the mirror could not confirm what it holds` |
| `WHY_NO_PRICE` | `no 15:30 price to size it` |
| `WHY_CASH` | `not enough cash in the paper account (the mirror never borrows)` |
| `WHY_SMALL_ACCOUNT` | `the paper account's equity is under $60,000.00, the least this size needs` (the amount formatted from the constant) |
| `WHY_ID` | `its order id would not fit Alpaca's documented limits` |
| `WHY_CUTOFF` | `it was {t:%H:%M:%S} New York time, past {last:%H:%M:%S}, the last moment this bot sends before Alpaca's {cutoff:%H:%M} cutoff` |
| `WHY_REFUSED` | `Alpaca refused it (HTTP {code})` |
| `WHY_UNREACHABLE` | `no answer from Alpaca ({error})` |
| `WHY_ALREADY` | `already sent` |
| `WHY_EARLY` | `an early-close day: Alpaca does not document its closing-auction cutoff for these days` |
| `WHY_KEYS` | `no Alpaca paper keys are stored` |
| `WHY_GUARD` | `the paper-account guard refused the keys or the address` |
| `WHY_FUND` | `the fund bots' Alpaca mirror is switched on in config/system.yaml (it treats the whole paper account as its own)` |
| `WHY_KILL` | `the kill switch is on` |
| `WHY_NOT_TODAY` | `the decision is not today's` |
| `WHY_ORDERS` | `the lab's own paper orders were not all recorded` |
| `WHY_CLOCK_SKEW` | `the paper account's clock is {s:.1f} s away from this Mac's` |
| `WHY_CLOCK_CLOSED` | `the paper account's clock says the market is closed` |
| `WHY_CLOCK_CLOSE` | `the paper account's clock says today's close is {t:%H:%M}, not {c:%H:%M}` |
| `WHY_ACCOUNT` | `the paper account cannot trade now (status {status}{blocked})`, where `{blocked}` is `, trading blocked` and/or `, account blocked` when those are true |
| `WHY_ACCOUNT_UNREACHABLE` | `the paper account could not be reached ({error})` |
| dry run | `dry run` |

`{error}` is the `AlpacaPaperError` text, which never contains a key, for example `paper broker unreachable:
ConnectionError` or `paper broker returned HTTP 500 for GET /v2/clock`.
