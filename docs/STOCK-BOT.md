# The stock bot (league 4's daily bot): specification

Written 2026-11-29, about 22:45 Pacific, on the owner's instructions; the fixes of 2026-11-30 (the independent
review and the red team's stop rules, `research/bank/bank.yaml` B012 to B020) are in sections 2, 2a, 6, 6a, 7 and 8.
Originally (`research/drafts/league-4/APPROVED.md`, the last
two sections). **Paper only.** Nothing here may place a real order, connect to a trading endpoint, or read a live key:
the only network calls are Alpaca's market-data API (data only, through the paper keys the lab already uses) and the
Discord webhook the lab already uses.

## 1. What it is

One bot that runs, every trading day, the league-4 rules listed in `config/stockbot.yaml` (the rules that pass the
held-back final; the file is written after the final). It reuses the exact rule classes of `qlab/stocks/rules.py` and
the exact panel of `qlab/stocks/panel.py`, so the live decision is the backtested decision: no rule is re-implemented.

```yaml
# config/stockbot.yaml (example shape)
stage: shadow            # shadow: decisions and would-be fills, no orders. paper comes only with the owner's yes.
capital: 10000.0         # pretend dollars, for the would-be fills and the P&L shown in Discord
rules:
  - id: D08
    strategy: predicted_dividend_run_up
    params: {...}        # exactly the draft's params
    capital_fraction: 1.0  # the rules' fractions sum to at most 1; each rule's own weights are scaled by it
    card: research/drafts/league-4/D08-predicted-dividend-run-up.md
control: {seed: 11}      # one coin-flip twin per rule (section 6)
```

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
  from Alpaca. The research caches are never written by the bot.
- **Today**: at `DECIDE`, today's 15-minute bars up to 15:30 (only bars that END by 15:30, so the free feed's 15-minute
  delay is respected) for every key the rules need and for the funds `ref` needs, plus today's official open. Fields the
  decision may not read (`C`, `H`, `L`, `V`, `VW`, `day` of today, bars after 15:30) are NaN in the live panel; the rules'
  look-ahead tests prove they do not read them.
- **Universe**: the month's top 200 from `data/reference/sp500/top200.csv`; for a month not in it, the bot ranks
  current members (the member list's last row, `data/reference/sp500/components.csv`) by median dollar volume over the
  60 sessions before the month, exactly as `qlab.data.stocks.rank` does, and stores it in `var/stockbot/top200_live.csv`.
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
3.35 or later). Switch code only between two ticks (the tick runs the working tree).

## 7. Discord (the existing webhook; every message labelled PAPER and SHADOW)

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

## 9. Commands

- `qlab stockbot status`: stage, rules, positions, last phases, alerts.
- `qlab stockbot replay YYYY-MM-DD`: run all four phases for a past session from cached data, print the messages, send
  nothing.
- `qlab stockbot run-phase PHASE [--dry-run]`: run one phase now, only inside its window (a decision only between
  15:47 and 15:58 on its day). With `--dry-run`, at any time, on a copy of the ledger and cache that is removed
  afterwards, printing the messages.
- `qlab stockbot tick`: one run of whatever is due (the fund tick starts it; see section 2a).
- `qlab stockbot resume --owner-yes`: restart after a suspension; the stop rules count from here.
- `qlab stockbot promote-to-paper`: refused unless ten sessions have run in shadow with matching replays, and the owner
  says so.
