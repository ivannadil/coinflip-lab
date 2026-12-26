# The stock bot (league 4's daily bot): specification

Written 2026-11-29, about 22:45 Pacific, on the owner's instructions; the fixes of 2026-11-30 (the independent
review and the red team's stop rules, `research/bank/bank.yaml` B012 to B020) are in sections 2, 2a, 6, 6a, 7 and 8.
Originally (`research/drafts/league-4/APPROVED.md`, the last
two sections). The paper stage (built 2026-12-11 from `research/drafts/d09-paper/SPEC.md`) is section 10.
**Paper only.** Nothing here may place a real order, connect to a live trading endpoint, or read a live key. The
network calls are Alpaca's market-data API (data only, through the paper keys the lab already uses), the Discord
webhook the lab already uses, and one more only in stage paper with D09's mirror switched on: Alpaca's paper trading
host, `https://paper-api.alpaca.markets`, reached by `qlab/stockbot/mirror.py` through the unchanged guards of
`qlab.execution.alpaca_paper.AlpacaPaper` (section 10.4). Nothing else in the stock bot can reach a trading host.

## 1. What it is

One bot that runs, every trading day, the league-4 rules listed in `config/stockbot.yaml` (the rules that pass the
held-back final; the file is written after the final). It reuses the exact rule classes of `qlab/stocks/rules.py` and
the exact panel of `qlab/stocks/panel.py`, so the live decision is the backtested decision: no rule is re-implemented.

```yaml
# config/stockbot.yaml (example shape)
stage: shadow            # always shadow: the stage is recorded in var/stockbot/state.db (section 10.1); another value
                         # here is a hand edit, and the bot then acts in shadow, alerts, and the session is not clean
capital: 10000.0         # pretend dollars, for the would-be fills and the P&L shown in Discord
rules:
  - id: D08
    strategy: predicted_dividend_run_up
    params: {...}        # exactly the draft's params
    capital_fraction: 1.0  # the rules' fractions sum to at most 1; each rule's own weights are scaled by it
    card: research/drafts/league-4/D08-predicted-dividend-run-up.md
control: {seed: 11}      # one coin-flip twin per rule (section 6)
alpaca_paper_mirror:     # D09's own switch for the Alpaca paper mirror (section 10.4); off by default
  enabled: false
  owner_words: null      # when enabled is true: the owner's yes, quoted, with its date
```

The stage switch is not in this file: `qlab stockbot promote-to-paper --owner-yes --owner-words "..."` and
`qlab stockbot back-to-shadow --owner-yes` record it in the ledger (section 10.1).

## 2. The day (New York time; the exchange calendar decides sessions and early closes)

| Phase | When (full day / 13:00 early close) | What |
|---|---|---|
| `OPEN_BOOK` | 09:50 / 09:50 | Book the would-be fills of every position the rules sell at today's open (D06 sells every night's picks at the open), at today's official open (Alpaca daily bar `o`, available with the free feed's 15-minute delay), and post them |
| `DECIDE` | 15:47 / 12:47 | Build the live panel with today's bars up to 15:30 (12:30), run each rule, take its holdings for tonight (`N[today]`) and the closing trades they imply, post the decisions. The decision's inputs (opens, declared actions) and the bars it read are kept for `CHECK` |
| `CLOSE_BOOK` | 16:20 / 13:20 | Book the would-be fills at today's official close (daily bar `c`), mark every position, post fills and the day's P&L. The pretend account earns the cash rate from its second session |
| `REFRESH` | 16:40 / 13:40 | Store today's complete daily bars, and 15-minute bars for the universe, the held keys and the funds, in the bot's own cache (the other members' daily rows only) |
| `CHECK` | 16:50 / 13:50 | The nightly self-check (section 6a), stop rules D and F, and on the week's last session the live test against 500 twins and the week's summary |

A phase runs once per session; re-running it changes nothing (idempotent). A missed decision is never made late:
`DECIDE` after 15:58 is skipped and logged, never chased. The bookkeeping phases (`OPEN_BOOK`, `CLOSE_BOOK`,
`REFRESH`, `CHECK`) catch up later, for every session since the last one the bot finished, however long the Mac slept.
Holdings are carried through each missed decision, and an earlier session's messages go out as one summary. All times
come from the exchange calendar and New York time, never the Mac's own time zone.

The order of a run: earlier missed decisions are skipped first (cheap). Today's decision runs next when its window is
open, so it never waits behind older bookkeeping. Then come the bookkeeping phases, oldest session first.

No bookkeeping phase starts inside the fund bots' order windows (08:30 to 09:18 and 15:20 to 15:45 on a full day,
from `config/system.yaml`), or from 15 minutes before the decision to the decision window's end.

## 2a. Its own process (from 2026-11-30)

The fund tick (`qlab/live/tick.py`, every 2 minutes) never runs the stock bot inside its own run any more. It looks
read-only at whether a stock-bot phase is due. If one is due and no stock-bot run is going, it starts
`qlab stockbot tick` as a separate process (its own session) and returns at once. That process
(`qlab/stockbot/runner.py`):

- takes the stock bot's own lock, `var/stockbot/lock`; a second run finds it held and exits;
- starts no bookkeeping phase after 10 minutes, and is stopped by an alarm after 25 minutes; its phase is tried again
  by the next run;
- writes a line per run to `var/logs/stockbot.log`.

A later tick kills a run that has held the lock for more than 30 minutes of awake time (the Mac's sleep is not
counted), and says so in Discord. It first checks that the process really is a `qlab.cli stockbot tick`; it never
kills anything else. Each run writes its start (`var/stockbot/last_start.json`) and its finish (`last_finish.json`). A
start with no finish after 15 minutes means the run died before it could say why, and a tick reports it once a day.
If the tick's read-only look at the ledger fails, it starts a run anyway, because the run's own open repairs a ledger
left mid-commit.

## 3. The live panel

- **History**: the research caches (`data/cache/stocks/daily`, `daily_all`, `bars15`) end on 2026-11-27. Every later
  session's complete data lives in the bot's own cache, `var/stockbot/cache/` (same file formats), filled by `REFRESH`
  from Alpaca. The research caches are never written by the bot. A year after theirs in which no fund's bars are
  stored yet (2027 until the `REFRESH` of 2027-01-04) holds every fund with no bars, as any day does before its
  `REFRESH`: so the decisions of 2026-12-24 to 2026-12-31, whose five sessions ahead reach 2027, and the decision and
  close of 2027-01-04 build their panels (`research/drafts/d09-year-end/NOTE.md`).
- **Today**: at `DECIDE`, today's 15-minute bars up to 15:30 (only bars that END by 15:30, so the free feed's 15-minute
  delay is respected) for every key the rules need and for the funds `ref` needs, plus today's official open. Fields the
  decision may not read (`C`, `H`, `L`, `V`, `VW`, `day` of today, bars after 15:30) are NaN in the live panel; the rules'
  look-ahead tests prove they do not read them.
- **Universe**: the month's top 200 from `data/reference/sp500/top200.csv`; for a month not in it, the bot ranks
  current members by median dollar volume over the 60 sessions before the month, exactly as `qlab.data.stocks.rank` does,
  and stores it in `var/stockbot/top200_live.csv`. The members are the research's list
  (`data/reference/sp500/components.csv`, which ends on 2026-08-18) with the changes since then on top
  (`live_changes.csv` beside it, read by `qlab/stockbot/members.py`). The first list made with them is January 2027's, on
  the evening of 2026-12-31; December's was made from the research's list alone. The research never reads the changes. A
  file that is missing, empty or has a row that does not fit stops both bots with the reason, on any day, rather than
  have a month ranked from the old members unnoticed. A stock that has just joined has no price stored yet: the
  month-end's `REFRESH` is tried again until its first download works, but not after 07:50 New York before the month's
  first session, whose decision needs a list. A WARNING names a stock that the list was made without, because Alpaca
  gave no price of it (`OPERATIONS.md`, "The stock bots' S&P 500 members").
- **Corporate actions**: past ones from Alpaca's raw and adjusted daily bars plus the corrections table, exactly as the
  research engine derives them; upcoming ex-dates (read at most 5 sessions ahead, as `known["exdate"]`) from Alpaca's
  market-data corporate-actions endpoint (`/v1/corporate-actions`, cash dividends, splits, spin-offs), checked
  2026-11-29 to list declared future ex-dates. A key whose upcoming actions cannot be fetched gets NaN flags, which the
  rules already treat as "not eligible".
- **Equivalence**: for any past session, the live panel built from data as it stood at 15:47 must give each rule the
  same `N[today]` as the research panel gives it. This is tested (section 8).

## 4. Fail closed

Missing or stale data (no 15:30 bar for more than 10% of the universe, a fund bar missing, the open missing, Alpaca
errors after retries, a calendar mismatch) means **no new entries** that session: exits that the rules call for are
still recorded, the reason is logged, and one alert goes to Discord. A crash in the stock bot must never stop the fund
bots' tick: the call is wrapped, logged and alerted.

## 5. The ledger and P&L (`var/stockbot/state.db`, SQLite)

Tables for decisions (session, phase, rule, key, action, target weight, reason), would-be fills (price source and
price), positions (rule, key, shares on the pretend capital, entry session and price), daily marks and P&L per rule,
and alerts. Would-be fills use the official open or close; costs are charged as in conventions 1.4 (max(floor, the key's
`rest` half-spread) + 0.35 bp a side) so the shadow P&L is comparable with the backtest. Dividends are credited on
ex-dates through the same total-return arithmetic as the engine.

## 6. The coin-flip control

For each rule, a control twin follows the rule's trades in time and size but holds, for each trade, a stock drawn at
random (fixed seed) from the same day's universe in the same volatility quintile, not already held by the twin, exactly
as `qlab.stocks.twins.stock_swap` draws it. It is booked like the rule and reported next to it, so the owner can see
whether the rule beats chance live. One control is noisy, so every Friday the whole live record is also tested against
500 such twins (`qlab.stocks.twins.twin_test`, the league's test). Their volatility is measured with the history before
the bot's first session (conventions 1.7).

## 6a. The nightly self-check (`CHECK`) and the stop rules

`CHECK` replays each decision twice. The decision keeps what it read: its bars to 15:30 (`today/<T>.bars.csv.gz`), its
opens and its declared actions (`today/<T>.inputs.json`).

1. **The exact replay**, with the very data the decision read (every other name's bars that day are cleared, as at
   15:47). It must give each rule the same book for the night and the same picks. If it does not, the decision is not
   a function of its inputs: a bug.
2. **The stored-data replay**, with the complete 15-minute bars REFRESH stored that evening, cut at 15:30 by the panel
   builder. After the exact replay matched:
   - **The same:** nothing to report.
   - **Different, and the bars the decision read differ from the stored ones:** the data were revised after 15:47 (the
     red-team memo's L6). An incident goes to the bank's watch lane, and the session stays clean.
   - **Different, and the bars were not revised:** the live and stored data paths differ, a bug.

Every bug gets a Discord warning and an incident for the bank, and the session is not clean. A decision made before
the bars were kept (2026-11-30) gets the stored-data replay alone, and any difference counts as a bug.

The stop rules (red-team memo, section 12) are read on the rule's net return in excess of cash, the series they were
measured on. A and B count from the bot's start, or from the owner's last restart (`resume`), so the fall that led to
a suspension does not suspend again. C and D keep the whole record.

| Rule | What | Flag (Discord warning) | Owner decides | Suspends (exits only) |
|---|---|---|---|---|
| A | Fall from the peak, by the bot's age | 10% / 14% / 22% / 31% / 42% | | 16% / 20% / 37% / 45% / 45% |
| B | Losses over 10 and 60 sessions | 11.5% (10), 21.5% (60) | | 17.1% (10) |
| C | Behind its coin-flip control over 60 / 126 / 252 sessions | 5.3% / 6.1% / 6.1% | 8.3% / 9.7% / 10.5% | |
| D | Behind 1.27 x SPY over 252 sessions | | 12.7% (calm bull years do this) | |
| E | Plumbing: a skipped or fail-closed decision, one finished after 15:50, a chase, an unexplained self-check difference | the session is not clean | | |
| F | Retire conditions: more than 40 of the universe without a sector; the quoted half-spread at 15:30 above 1.5 times the model's over 100 trades | | the owner decides on retiring | yes |

A warning, a review or a retire condition is sent when its condition starts, not every day it lasts.

**Reverting the code.** The bot from 2026-11-30 adds a `cash` column to the ledger's `marks`. Code from before then
cannot write marks to such a ledger. To go back, first drop that column (`ALTER TABLE marks DROP COLUMN cash`, SQLite
3.35 or later). The paper-stage build (2026-12-11) adds the table `stage_events` to the ledger and, from a promotion
on, the file `var/stockbot/paper.db`; code from before it ignores both, but it also knows no paper stage, so go back only
while the stage is shadow. Switch code only between two ticks (the tick runs the working tree).

## 7. Discord (the existing webhook; every message labelled PAPER, and SHADOW or PAPER by the stage it acted in)

Every message about a session the bot acted in shadow starts `Stock bot [SHADOW]`, as below. A session it acted in
stage paper starts `Stock bot [PAPER]` instead (before that session's decision, the stage recorded for it decides),
and its decision and close messages speak of orders (section 10.5). The shadow texts are unchanged.

- After `OPEN_BOOK`: "Stock bot (shadow): sold at the open: ...", with prices, when there were sales.
- After `DECIDE`: one message per rule: buys and sells for the close, with each key's ticker, the reason in a few
  words (for example "fell most against its sector over trading hours"), and the number held after the close; "no
  change" days get one short line.
- After `CLOSE_BOOK`: fills at the close with prices; today's P&L per rule and for its control twin; positions held.
- Right after it, the portfolio in plain words (from 2026-12-02, the owner's request of 12-01): each book's value
  against its start and today; every holding with the price paid, today's official close and the change since it
  was bought (the price alone, adjusted for any split the close panel shows; dividends not counted); what was sold
  today; the rule's lead or lag against its coin-flip control; and the fund account from its daily report
  (`reports/daily/<date>.json`, which the fund tick's `POST_CLOSE` writes before `CLOSE_BOOK`). Not sent for
  sessions caught up after a sleep (the latest close sends its own); a failure to build it is one alert and never
  stops the close.
- On the week's last session, after `CHECK`: the week's summary, with each rule and its control since the start, the
  test against 500 twins, the week's self-checks, the clean-session count and any stop-rule warnings.
- Alerts (fail closed, errors, missed phases, self-check differences, stop rules) as separate messages, at most one per
  cause per day.
- After a sleep: one summary of everything the earlier sessions would have posted.
- Message text is plain and short; nothing that is not already in the lab's reports.

## 8. Tests that must pass before it runs

1. **Replay equivalence**: for each configured rule, replay the live path on every session from 2026-07-01 to
   2026-11-27 using the cached data presented as it would have been at 15:47 (bars to 15:30 only), and compare the
   holdings with the research engine's weights for the same rule on the research panel: identical on every session.
2. **Fill and P&L arithmetic**: on the same replay, the shadow ledger's daily P&L equals the engine's daily net return
   for the rule (to 1e-9) when both start from the same holdings.
3. **Fail closed**: missing 15:30 bars, a missing fund, Alpaca errors, a stale calendar each give no new entries and
   one alert; a crash inside the stock bot does not stop the fund tick.
4. **Idempotency**: running each phase twice gives the same ledger and the same messages once.
5. **Times**: full and early-close days, a session after a holiday, daylight-saving changes.
6. **Messages**: the text of each Discord message for a replayed day, checked against a fixed expected text (no network:
   a fake notifier).
7. **The fixes of 2026-11-30**, one test each (`research/bank/bank.yaml`, B012 to B020): the fund tick only starts
   the bot's own run; the lock and the time budget; a long sleep caught up in full; today's decision first and the quiet
   windows; `run-phase` windows and dry runs; the nightly self-check; stop rules C, D and F and `resume`; the cash
   rate; REFRESH's 15-minute bars.
8. **The portfolio message (2026-12-01)**: its fixed text; split adjustment; sent once a session right after the
   close message, matching the ledger's marks, holdings and sales and the fund report; a failure to build it is one
   alert while every phase still finishes; none for sessions caught up after a sleep.
9. The whole test suite passes, `qlab bank check` included.
10. **The paper stage (2026-12-11)**: `tests/test_d09_paper_build.py` (the builder's) and `tests/test_d09_paper_spec*.py`
    (a blind tester's, written from `research/drafts/d09-paper/SPEC.md` alone): the stage record and its hand edits,
    every refusal of the promotion, paper deciding and booking exactly as shadow (parity to the cent on every session,
    reruns changing nothing), the pre-order checks, planted parity differences, the kill switch and the automatic
    returns to shadow, the mirror on a fake transport only (its cutoff, clock, account, cash, ids, partial fills and
    reconciliation; never the network: every test module trips on any socket connect), dry runs and replays that
    send nothing, the commands, the messages' fixed texts and the backup of `var/stockbot/paper.db`.

## 9. Commands

- `qlab stockbot status`: stage, rules, positions, last phases, alerts.
- `qlab stockbot replay YYYY-MM-DD`: run all four phases for a past session from cached data, print the messages, send
  nothing.
- `qlab stockbot run-phase PHASE [--dry-run]`: run one phase now, only inside its window (a decision only between
  15:47 and 15:58 on its day). With `--dry-run`, at any time, on a copy of the ledger and cache that is removed
  afterwards, printing the messages.
- `qlab stockbot tick`: one run of whatever is due (the fund tick starts it; see section 2a).
- `qlab stockbot resume --owner-yes`: restart after a suspension; the stop rules count from here.
- `qlab stockbot replay YYYY-MM-DD [--stage paper] [--compare] [--ledger PATH]`: `--stage paper` seeds the sandbox
  into stage paper first; `--ledger PATH` replays from a copy of `state.db` (a daily backup from the evening before)
  and the bot's stored data only, never downloading; `--compare` runs the session in shadow and in paper from the same
  inputs and prints `decisions: identical` and `books: paper equals shadow (parity matched)` (and, with `--ledger`,
  whether the replay equals the live decision), exit 0 only when all match. Replays always send nothing.
- `qlab stockbot run-phase PHASE --dry-run [--stage paper] [--as-of HH:MM] [--ledger PATH]`: the dry run on a copy, in
  stage paper if asked (seeded on the copy), as if it were HH:MM today (after today's close only), from a backup
  ledger; it prints the paper orders and the mirror's intents. These options are refused without `--dry-run`.
- `qlab stockbot promote-to-paper --owner-yes --owner-words "..."`: the move to stage paper (section 10.2). Without
  `--owner-yes` it prints the first check that fails.
- `qlab stockbot back-to-shadow --owner-yes [--owner-words "..."]`: back to shadow from the next decision that has not
  run.
- `qlab stockbot mirror-check`: reads the Alpaca paper account (clock, account, positions) and sends nothing; run it only
  with the owner's yes, as part of turning the mirror on.

## 10. The paper stage (built 2026-12-11; `research/drafts/d09-paper/SPEC.md` is the full specification)

**Not switched on by the build.** D09 stays in shadow until the owner says yes to the promotion, and the Alpaca paper
mirror stays off until he says a separate yes after it (SPEC section 13).

### 10.1 The stage

The stage lives in one place: the append-only table `stage_events` in `var/stockbot/state.db`. Each row says to which
stage (shadow or paper), from which session (its effective session: the first decision that acts in it), why (the
owner's word, the kill switch, a parity error, paper orders that could not be recorded, a promotion that could not be
completed, or a replay's or dry run's seeding of a copy), the owner's yes and words when he gave them, and the clean
counts. Each row carries the SHA-256 of itself and the row before it, and the flag `stage_head` holds the last row's
id and sha, so a hand edit anywhere is found (`qlab.stockbot.stage.verify`). The stage of a session comes from the
event in force: the last event whose effective session is that session or earlier. Its id is the paper stage's number.

A hand edit (`stage: paper` in `config/stockbot.yaml`, a changed or deleted row, a missing head, an event the bot never
writes, a replay's event in the live ledger) makes the bot act in shadow (no orders, no mirror), sends one ERROR alert a
session, and the session is not clean: the streak of ten restarts.

### 10.2 Promotion and the way back

`promote-to-paper` checks, in order: ten clean sessions in a row; not suspended; the stage record sound; not already
in paper; every rule sealed, unchanged and closing-only (a rule that sells at the open is refused: this build places
closing-auction orders only); the mirror switched off; the kill switch off; nothing waiting to be booked (every session
up to the last one fully booked); not inside the run-up to today's decision (15:32 New York, 12:32 on an early close);
and the owner's yes with his words quoted. It records one event that takes effect at the next decision, and opens the
paper book from the shadow book as it stands (its positions, and an opening mark at the last booked close).

`back-to-shadow --owner-yes` needs nothing else: stopping must be easy. It takes effect from the next decision that has
not run. Three automatic returns to shadow fail closed: the kill switch file (`var/KILL`) at the start of a paper
decision (that decision acts in shadow; the session stays clean: it was the owner's stop), paper orders that could not
all be recorded, and a parity error (both from the next session, and that session is not clean). Nothing returns the
bot to paper by itself: a return always needs ten clean sessions in a row and the owner's yes. The kill switch closes
nothing: a sale the rule did not decide would be a new decision.

### 10.3 The paper book (`var/stockbot/paper.db`, never the fund bots' `var/paper.db`)

In stage paper each closing trade of D09's own book (the decision's `buy` and `sell` rows) becomes a closing-auction
(`cls`) order with the order model of `qlab/execution/broker.py`: id `D09:YYYY-MM-DD:DECIDE:KEY`, the lifecycle SIGNAL,
RISK_CHECK, PROPOSED, ACCEPTED (or REJECTED by a named pre-order check), FILLED (or EXPIRED), POSITION_UPDATE, and the
book's PERFORMANCE_UPDATE, every step an event. The orders are written right after the decision commits; the decision
never waits on them and is never undone for them. The pre-order checks: an exchange session, the lab in paper mode,
the stage, fresh data and no suspension (buys only), the stock tradable (buys only), no leverage, the decision finished
inside its window, and the kill switch off. A REJECTED order or a failed write ends the paper stage from the next
session.

The orders fill in CLOSE_BOOK at the official close with the shadow book's own arithmetic: an order's real size is its
weight of the book's equity (its shares are indicative only), its value is that weight times the equity at the close,
its cost that value times the stock's conventions-1.4 rate. So the paper book equals the shadow book, and CHECK proves
it every night (parity, to $0.005 and weights to 1e-12: every trade, its price, value and cost; every holding, its
weight, entry and price; the equity and the cash). A difference is a bug: the session is not clean, an ERROR alert and
an incident go out, and the bot goes back to shadow. D09 never sells at the open, and the coin-flip control stays booked
in shadow only, as before.

`qlab/execution/sim.py` is not used: its fills are in shares fixed when an order is sent, which cannot equal the
shadow book to the cent. Share-level reality (whole shares, Alpaca's own fills) is the mirror's to show.

### 10.4 The Alpaca paper mirror (`qlab/stockbot/mirror.py`; off by default)

Only in stage paper, with `alpaca_paper_mirror: {enabled: true, owner_words: "..."}` in `config/stockbot.yaml`, and only
after the paper orders are recorded: it copies them to Alpaca's paper account as whole-share `cls` market orders at a
fixed 5 times the book (a code constant, chosen before any result; about $2,500 a position, half of a default $100,000
paper account). It sends nothing on an early-close day (Alpaca does not document that cutoff), nothing at or after
15:49:30 (30 seconds before Alpaca's 15:50 cutoff; the time is read before every call, each call has a 5-second
timeout), nothing while the fund side's mirror (`execution.alpaca_paper.enabled` in `config/system.yaml`) is on or the
kill switch is on, and nothing when Alpaca's clock is more than 5 seconds from this Mac's or names another close, or the
account is not ACTIVE, blocked, or under $60,000 of equity. It sells only shares it bought itself in this paper stage
(never the owner's, never short) and buys only with the account's cash (never on margin). Each order id
(`qlab-D09-YYYYMMDD-DECIDE-KEY`) is written before it is sent and is never sent twice. It reads its fills at CLOSE_BOOK
and CHECK, reports partial fills, the whole-share gap and the gap to the official close against the cost model (a rough
check: Alpaca fills paper closing orders at its own quote), and reconciles what it holds with the account. Every mirror
problem is a WARNING recorded as mirror health; none touches the paper book or the clean count. On a return to shadow
it sells nothing: what it holds stays in the account until the owner closes it there. An order Alpaca answers with an
HTTP error, a 5xx included, is recorded as `rejected` and is final: it is never looked up again, so if Alpaca in fact
accepted it behind that error, its shares stay in the account, the mirror never sells them, and the owner can see and
close them in Alpaca's dashboard.

Dry runs and replays use a recording mirror that plans the same way and never reads a key or sends anything.

### 10.5 Messages, status and backups

In stage paper: the decision's message lists the orders for the closing auction and the mirror's line; the close
message lists the orders filled (and any not filled) and the mirror's fills; the portfolio and the week's summary carry
the PAPER prefix, the week with the paper orders, the parity checks and the mirror's week. A stage change has its own
message (promoted, back in shadow on the owner's word, the kill switch, a parity error, orders not placed).
`qlab stockbot status` shows the stage from the ledger (never from the YAML), whether the record is verified, the paper
book and its parity record, the mirror, ended paper stages and the last three stage events. The daily backup copies
`var/stockbot/paper.db` as `stockbot-paper.db` whenever it exists (docs/BACKUPS.md).
