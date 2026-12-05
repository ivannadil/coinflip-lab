# The options bot: the interface

Paper trading only, stage **shadow**: decisions and would-be fills, never an order, never a trading endpoint, never a
key printed. Written 2026-12-04 at about 22:30 Pacific by the session "options-bot", after cards O01 and O02 were
committed (02eb45f) and before any code or any options data. This page turns the two cards into names, inputs and
outputs, so that one agent can build the code and another can write its tests without reading each other's work.

**Order of authority.** The cards (`O01-weekly-cash-secured-put.md`, `O02-one-session-put.md`) decide every trading
rule; `APPROVED.md` decides what data may be read. Where this page disagrees with a card, the card wins and the
disagreement is a bug in this page. Where this page is silent, follow the stock bot (`docs/STOCK-BOT.md`,
`qlab/stockbot/`), which is the model: own process, own lock, catch-up, fail closed, self-check, Discord.

**What it is.** One daily bot, `qlab/optionsbot/`, separate from the stock bot, with its own ledger
(`var/optionsbot/state.db`). It runs two cards and their declared neighbours as **books** of pretend money, each with
a **control** book. Nothing it does can touch the fund bots, the stock bot or their ledgers.

## 1. Books

| Book id | What | Discord |
|---|---|---|
| `O01` | O01's baseline | daily |
| `O01.n1` .. `O01.n4` | O01's four neighbours, in the card's order (params = baseline params updated with the neighbour's `params`) | weekly summary only |
| `O02`, `O02.n1` .. `O02.n4` | the same for O02 | as above |
| `<book>.control` | each book's control (section 5) | with its book |

Each book starts with $100,000 of cash (`capital` param) on the bot's first session and keeps its own cash, positions,
marks and cycles. Books never share cash. Neighbours and controls are exempt from the kill rules (section 8) but are
otherwise run exactly like the baselines.

## 2. The day (New York time; `qlab.cal` decides sessions and early closes)

| Phase | When (full day / 13:00 early close) | What |
|---|---|---|
| `OPEN_BOOK` | open + 20 min (09:50) | sell any shares a book holds from an assignment, at the session's official open (Alpaca daily bar `o`), paying 1.5 bp of their value. Nothing else |
| `DECIDE` | close - 15 min (15:45 / 12:45); window ends close - 5 min (15:55 / 12:55) | read the inputs once, store them, run `engine.decide` for every book, book the fills |
| `CLOSE_BOOK` | close + 20 min (16:20 / 13:20) | expiry and assignment of puts still open on their expiry session; marks; the controls' re-set (section 5); interest; dividends; daily values; kill rule A; the day's message |
| `CHECK` | close + 50 min (16:50 / 13:50) | the self-check (section 9), the fill check (section 7), kill rules C, K, X, E, F; cycles; checkpoints; the weekly summary on the week's last session |

- A phase runs once per session; running it again changes nothing (idempotent).
- **A missed `DECIDE` is never made late**: after the window it is recorded `SKIPPED` with the reason, the session is
  not clean, and the books keep what they hold (a put that then reaches its expiry is handled by `CLOSE_BOOK`).
- **Catch-up.** `OPEN_BOOK`, `CLOSE_BOOK` and `CHECK` run later for every unfinished session since the bot's first
  session, oldest first, however long the Mac slept. Messages of caught-up sessions go out as one summary.
- **Order of a run:** earlier missed decisions are skipped first; today's `DECIDE` next if its window is open; then the
  bookkeeping phases, oldest session first.
- **Quiet windows.** No bookkeeping phase starts inside the fund bots' order windows or the stock bot's decision
  run-up (reuse `qlab.stockbot.clock.quiet`), nor from 15 minutes before this bot's `DECIDE` to its window's end.
- **First session.** `config/optionsbot.yaml` `first_session: 2026-12-07`. Nothing before it is ever due.
- `qlab/optionsbot/clock.py` mirrors `qlab/stockbot/clock.py`: `PHASES = ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK",
  "CHECK")`, `times(session) -> dict` (keys `open`, `close`, each phase, `DECIDE_LAST`; tz-aware New York),
  `due(now, status, sessions)`, `window_check(session, phase, now)`, `quiet(now)`.

## 3. The decision's inputs (`DECIDE`), read once, stored, never re-read

Read through `qlab.data.minute._get` only. The decision moment `m` is the time these reads have all returned, on the
Mac's clock (the cards' clarification of 2026-12-05; it was first "the time the chain request is sent"):
1. **SPY's one-minute bars** (SIP feed, raw) that end by close - 30 min (15:30), requested with end 15:29:59. The
   **reference price** is the close of the bar that ends exactly at close - 30 min (the bar starting 15:29). If it is
   missing, the close of the latest bar that ends after close - 40 min (15:20). If none, the reference price is
   `None` (fail closed). Reusing `qlab.stockbot.feed.window_bars` is fine.
2. **The chain**: `GET /v1beta1/options/snapshots/SPY` with `feed=indicative`, `type=put`,
   `expiration_date_gte=<session>`, `expiration_date_lte=<session + 45 calendar days>`,
   `strike_price_gte=<0.93 x reference>`, `strike_price_lte=<1.01 x reference>`, `limit=1000`, all pages. Plus
   `GET /v1beta1/options/snapshots` with `symbols=` every open put of any book that the chain did not return.
   Three tries in all (one call of `_get` already retries network errors; a call that raises is tried again twice).
3. **The T-bill rate** of the previous session (annual, decimal) from `data/cache/daily/_IRX.csv.gz` (percent; divide
   by 100), the last value on or before the previous session. Older than 5 sessions: use it and flag the session.

Stored at once as `var/optionsbot/inputs/<YYYY-MM-DD>.json.gz`: the decision moment, the request parameters, every
raw response, the bars, the reference price and the rate. Its sha256 goes in the ledger. The self-check and every
later step read this file, never Alpaca again, for anything the decision used.

**A quote** (from a snapshot's `latestQuote`) is the dict `{"bid": bp, "ask": ap, "bid_size": bs, "ask_size": as,
"t": t}` with `t` parsed as a UTC timestamp. **Listed** means returned by these requests with an OCC root of exactly
`SPY`.

## 4. `qlab/optionsbot/engine.py`: the pure part (no I/O, no clock, no randomness)

Every function below is deterministic and is the only place its rule is written. Dates are `datetime.date` or
anything `pandas.Timestamp` accepts; prices are floats in dollars.

### Constants

    FEE_ORF = 0.015          # per contract, buys and sells
    FEE_OCC = 0.025          # per contract, buys and sells (charged in December 2026 too, per the cards)
    FEE_CAT = 0.0003         # per contract, buys and sells
    SEC_RATE = 0.0000206     # times the sale value, sells only
    TAF_FROM = date(2027, 1, 1); TAF_PER_CONTRACT = 0.00329   # sells only, from TAF_FROM; 0 before
    SHARES_COST_BP = 1.5     # selling assigned shares at the official open
    MULTIPLIER = 100
    STRIKE_SLACK = 0.01      # no listed strike within 1% below the target: fail closed
    CLOCK_ALLOWANCE = timedelta(seconds=5)   # a quote may be stamped this much after the moment (two clocks)
    IV_LOW, IV_HIGH, IV_TOL = 0.01, 5.0, 0.0001

### OCC symbols

- `parse_occ(symbol) -> Occ` with fields `root` (str), `expiry` (date), `kind` ("P" or "C"), `strike` (float). The last
  15 characters are `YYMMDD`, `C`/`P` and 8 digits (strike x 1000); the root is everything before them, 1 to 6
  capital letters. Anything else raises `ValueError`. `parse_occ("SPY261211P00725000")` gives root "SPY", expiry
  2026-12-11, kind "P", strike 725.0.
- `occ_symbol(root, expiry, kind, strike) -> str`, the inverse (strike rounded to the nearest 0.001).

### Sessions, expiries and strikes

- `standard_monthly_expiry(year, month) -> date`: the third Friday of that month, or the last session before it when
  that Friday is not a session.
- `is_sale_session(rule, session) -> bool`:
  - `"every"`: every session;
  - `"week_last"`: the last session of its calendar week (Monday to Friday) on the exchange calendar;
  - `"monthly_expiry"`: `session == standard_monthly_expiry(session.year, session.month)`;
  - `"single_night"`: the next session is the next calendar day.
- `choose_expiry(rule, session, listed, max_days) -> date | None` (`listed`: the listed expiry dates; `max_days` may be
  `None`):
  - `"next_week_last"`: the latest listed date in the calendar week (Monday to Friday) after the session's week;
  - `"next_session"`: the earliest listed date after the session; `None` if it is more than `max_days` calendar days
    after the session;
  - `"second_session"`: the second-earliest listed date after the session; `None` past `max_days`;
  - `"next_monthly"`: `standard_monthly_expiry` of the month after the session's month, if listed.
  - `None` when nothing qualifies.
- `choose_strike(target, strikes) -> float | None`: the highest strike `<= target`; `None` if there is none or if it is
  below `target x (1 - STRIKE_SLACK)`.

### Quotes, size, fees, exits, expiry

- `quote_problem(quote, moment, side, n, max_age_min) -> str | None`: `None` when usable, else a short reason. Usable:
  `quote` not `None`; bid and ask present with `0 <= bid <= ask` and `ask > 0`;
  `moment - max_age_min <= t <= moment + CLOCK_ALLOWANCE` (`CLOCK_ALLOWANCE` = 5 seconds, the cards' clarification of
  2026-12-05);
  the size on the side used (`ask_size` for `"buy"`, `bid_size` for `"sell"`) at least `n`; for `"sell"`, `bid >= 0.01`.
- `contracts_for(cash, strike) -> int`: `floor(cash / (MULTIPLIER x strike))`, at least 0.
- `day_fees(fills, session) -> dict`: `fills` is a list of `{"side": "sell" | "buy", "n": int, "price": float}` (one
  book, one session). Per contract: ORF, OCC, CAT on every fill; on sells the SEC fee `SEC_RATE x price x MULTIPLIER x
  n` and, from `TAF_FROM`, `TAF_PER_CONTRACT x n`. Each fee type is summed over the list and rounded **up** to the next
  cent. Returns `{"orf", "occ", "cat", "sec", "taf", "total"}`. Example from O01: buy 1 and sell 1 at $6.00 in 2026 ->
  0.03, 0.05, 0.01, 0.02, 0.00, total 0.11. Expiry, exercise and assignment are not fills and cost nothing.
- `exit_signal(take_profit, stop_multiple, sale_price, ask) -> "take_profit" | "stop" | None`: take profit when
  `take_profit` is set and `ask <= take_profit x sale_price`; else stop when `stop_multiple` is set and
  `ask >= stop_multiple x sale_price`; else `None`.
- `expiry_outcome(strike, official_close) -> "assigned" | "expired"`: assigned when `official_close <= strike - 0.01`.
- `night_interest(cash, annual_rate, days) -> float`: `cash x annual_rate x days / 360` (`research/CONVENTIONS.md`).

### The control's delta (Black-Scholes, European)

- `bs_put(S, K, T, r, q, sigma) -> float`; `T` in years (calendar days / 365), `r` and `q` continuous annual rates.
- `implied_vol(price, S, K, T, r, q) -> float`: bisection on sigma in `[IV_LOW, IV_HIGH]` until the price error is at
  most `IV_TOL`; a price below `bs_put` at `IV_LOW` gives `IV_LOW`, above it at `IV_HIGH` gives `IV_HIGH`.
- `put_exposure(S, K, T, r, q, sigma) -> float`: `exp(-q T) x N(-d1)`, the shares per share of contract that a short put
  is long (a number between 0 and 1), with `d1 = [ln(S/K) + (r - q + sigma^2 / 2) T] / (sigma sqrt T)`.
- `time_to_expiry(quote_t, expiry) -> float`: calendar days from `quote_t` to the official close of the expiry session
  (`qlab.cal.session_close`), divided by 365.

### The decision

    decide(spec: BookSpec, state: BookState, inputs: DecisionInputs) -> Decision

- `BookSpec`: `book` (id), `card` ("O01"/"O02"), `params` (the card's params updated with the neighbour's),
  `kill_rules_apply` (bool).
- `BookState` (before the decision): `cash`, `put` (`None` or `{"symbol", "strike", "expiry", "n", "sale_price",
  "sale_session"}`), `shares` (assigned shares not yet sold; normally 0), `suspended` (bool).
- `DecisionInputs`: `session`, `moment` (tz-aware), `reference` (float or `None`), `quotes` (dict OCC symbol -> quote
  or `None`, every listed SPY put), `rate`.
- `Decision`: `actions` (list, in the order taken, each `{"step": "close_out" | "take_profit" | "stop" | "sale",
  "symbol", "side": "buy" | "sell", "n", "price", "quote_t"}`), `fees` (the `day_fees` dict of these actions),
  `cash_after`, `put_after` (as `BookState.put`), `problems` (list of short reasons; non-empty means the session was
  fail-closed for this book), `notes` (list; for example `"bid below intrinsic"`).

The steps, exactly as the cards' rule 3, using `params`:
1. **Close-out.** If a put is open and its expiry is the session: buy it back at the ask if its quote is usable for
   `"buy"` with its `n`; otherwise record the problem, keep the put, sell nothing this session, and stop.
2. **Exits** (only when `take_profit` or `stop_multiple` is set): if a put is still open and the session is before its
   expiry, and its quote is usable for `"buy"`: buy back when `exit_signal` says so. After an exit, nothing is sold
   until the next sale session (the sale step only runs on sale sessions anyway; a book that exited earlier the same
   session does not sell that session).
3. **Sale.** If no put is open, the book is not suspended, the session is a sale session (`sale_sessions`), and the
   reference price is not `None`: expiry by `choose_expiry` over the listed expiry dates, strike by `choose_strike` with
   `target = reference x (1 - moneyness)` over the strikes listed at that expiry, `n = contracts_for(cash after step 1,
   strike)`; two listed standard contracts at one strike and expiry, or none at all, fail closed; `n = 0` sells nothing
   and adds the problem "one contract does not fit"; otherwise sell `n` at the bid if the quote is usable for `"sell"`.
   Any failure is a problem and nothing is sold.
4. **Suspended books** do step 1 normally, and instead of steps 2 and 3 buy back any open put at a usable ask.
5. **Cash.** Each sale adds `bid x 100 x n`; each buy subtracts `ask x 100 x n`; `day_fees` of all the book's actions
   is subtracted once.
6. **Notes.** For an open put after the steps, note `"bid below intrinsic"` when its stored bid is below
   `strike - reference` (the early-exercise count of the cards' rule 10).

`decide` never reads anything stamped after `moment + CLOCK_ALLOWANCE`: such a quote is unusable by `quote_problem`.

## 5. The controls

Each book's control holds SPY shares equal to its book's market exposure, re-set once a session in `CLOSE_BOOK`
(after the close, because the price it trades at is read then), and the rest in T-bills:
- After a `DECIDE` that ran: target shares = `put_exposure(S, K, T, r, q, sigma) x 100 x n` for the book's open put
  (after the decision), with sigma = `implied_vol(mid of that put's stored quote, ...)`, S = the close of SPY's
  one-minute bar that contains that quote's timestamp, K the strike, r the stored rate, q = `dividend_yield`, T =
  `time_to_expiry(quote's t, expiry)`; 0 when no put is open. If the open put's quote was unusable, the control keeps
  its shares and the session is flagged.
- Shares the book holds from an assignment count one for one (the control holds them too, until the book sells them
  at the open; then it trades at that open).
- After a `DECIDE` that was skipped: the control keeps its shares.
- It trades the difference at S, paying `control_cost_per_share` (0.005) a share; fractional shares; SPY's cash
  dividends credited on ex-dates (from `data/cache/daily/SPY.csv.gz`, column `dividend`, or Alpaca's corporate
  actions); cash earns T-bill interest exactly as the books' does.

## 6. Bookkeeping (`OPEN_BOOK`, `CLOSE_BOOK`)

- **Expiry.** A put still open at `CLOSE_BOOK` of its expiry session expires: `expiry_outcome(strike, SPY's official
  close)`. Assigned: the book pays `strike x 100 x n` and holds `100 x n` shares; expired: the put is removed. Either
  way the session is not clean if the decision was missed. `OPEN_BOOK` of the next session sells the shares at the
  official open minus 1.5 bp.
- **Marks** (`CLOSE_BOOK`): each open put's mid, (bid + ask) / 2, from `GET /v1beta1/options/snapshots?symbols=...`
  (indicative), used only if `0 <= bid <= ask`, `ask > 0` and its `t` lies in the 30 minutes up to `close + 20 min`;
  otherwise the previous mark is carried (a put sold that day carries its sale price) and the session is flagged. A
  catch-up run never uses a quote stamped after `close + 20 min` (it carries the mark instead).
- **Value** of a book = cash - `100 x n x mark` + shares x SPY's official close. The control's value = cash + shares x
  SPY's official close.
- **Interest**: at `CLOSE_BOOK` of session t, each book and control earns `night_interest(cash held at the end of the
  previous session, rate of the previous session, calendar days from the previous session to t)`. The first session
  earns none.
- Daily return = value / previous value - 1. Messages and kill rule A read these values.

## 7. Cycles, costs and the fill check (`CHECK`)

- **A cycle** of a book runs from one sale-session decision to the next (O02: every session). At each boundary the
  book is all cash (after a close-out, before a sale). Cycle return = cash at this boundary / cash at the previous one -
  1; the control's cycle return uses its value at the same moments, with shares valued at the close of SPY's one-minute
  bar that contains the buy-back quote's timestamp (the sale quote's when no put was open; the decision moment when
  neither). **Lead** = book cycle return - control cycle return. A missed boundary is dropped and the cycle runs on.
- **Cycle costs** (kill rule K) = (half the quoted spread at the sale + half at the buy-back) x 100 x n + the fees of
  both, divided by `strike x 100 x n`.
- **The fill check.** For every option fill of the session, read `GET /v1beta1/options/trades` for that contract from
  `quote_t - 5 min` to `quote_t + 5 min`. A sale passes if its price is at or below the highest trade price; a buy
  passes if its price is at or above the lowest; no trade means "unchecked". It never changes a fill.

## 8. Kill rules (baselines `O01` and `O02` only)

Numbers from the cards' "Kill rules" tables, kept in `config/optionsbot.yaml` per card with the card cited:

| Rule | Reads | O01 | O02 |
|---|---|---|---|
| A | fall from the peak of the daily value, from the start or the owner's last `resume` | flag 9%, owner decides 18%, suspend 27% | same |
| C | sum of cycle leads ended in the last 60 / 252 sessions | flag below -4% / -8%, owner decides below -6% / -12% | same |
| K | median cycle cost of the latest 50 cycles, from the 50th cycle | flag above 0.024%, owner decides above 0.048% | flag above 0.0048%, owner decides above 0.0095% |
| X | failed fill checks among the latest 100 checked fills | flag above 10, owner decides above 25 | same |
| E | a skipped, late, chased or fail-closed decision; a carried mark; a failed fill-check read; a self-check difference | the session is not clean | same |
| F | a tombstone or forward-test retire condition | owner decides; suspends | same |

A warning, a review or a suspension is sent when it starts, not every day it lasts. **Suspended** means: exits only
(`decide` step 4) until `qlab optionsbot resume --owner-yes BOOK`, which restarts rule A's peak from that day.

## 9. The nightly self-check (`CHECK`)

1. **Exact replay.** Rebuild every book's `decide` from the stored inputs file and the stored pre-decision state. The
   actions, prices, sizes, fees and cash must match the ledger to the cent. A difference is a bug: alert, incident,
   session not clean.
2. **Inputs integrity.** The stored file's sha256 must match the ledger's.
3. **Look-ahead.** No quote that `decide` used is stamped after the decision moment plus `CLOCK_ALLOWANCE`, and no bar
   ending after
   close - 30 min was read for the reference price.

## 10. The forward test (`CHECK`)

- At every 252nd session from the first (at most ten), per baseline: `t = qlab.backtest.stats.hac_tstat(leads)` over
  all completed cycles, and the neighbours' agreement (the median of the four neighbours' mean lead per year, each over
  its own control, is positive and at least half the baseline's).
- O01: "proven" needs t >= 2.84 with agreement; O02: t >= 3.64. Retire flags: t <= -2.0 at any checkpoint; t < 0 at the
  third checkpoint. The result goes to Discord and the ledger; the label UNPROVEN changes only by the owner's decision.

## 11. Discord (the lab's notifier; every message "Options bot [SHADOW]"; every card named with "UNPROVEN")

- After `DECIDE`: one message: per baseline, what it bought back and sold (contract in words, for example "SPY put,
  strike 725, expiring Fri 11 Dec"), at what price, the credit or debit in dollars, the fees, and the reason; "no
  change" on a hold day; any fail-closed reason.
- After `CLOSE_BOOK`: per baseline: the open put and its mark, the book's value and today's change, its control's
  value and change, the lead since the start, SPY's close; expiries and assignments.
- On the week's last session, after `CHECK`: the week's summary: each baseline and its control since the start, the
  neighbours and their controls, cycle leads so far, median costs, fill-check counts, clean sessions, kill-rule states.
- Alerts (fail closed, a skipped decision, a self-check difference, a kill rule, runner errors): separate, at most one
  per cause per day. After a sleep: one summary of the caught-up sessions.

## 12. Process, CLI and config

- **Runner** (`qlab/optionsbot/runner.py`): exactly the stock bot's design (`qlab/stockbot/runner.py`): `qlab
  optionsbot tick` as its own process (`start_new_session=True`), lock `var/optionsbot/lock`, soft budget 600 s, alarm
  1500 s, a later tick kills a run holding the lock over 1800 s of awake time only if it is a `qlab.cli optionsbot
  tick` process, `last_start.json` / `last_finish.json`, one line per run in `var/logs/optionsbot.log`,
  `launch(now, notifier)` for the fund tick (read-only look at what is due; start a run only when something is).
- **The fund tick** (`qlab/live/tick.py`): `_options_bot(rt, now, out)` called right after `_stock_bot`, with a test
  hook `OPTIONS_BOT = None`, skipped in sandboxes, wrapped so that any failure is logged and alerted at most once a day
  and never fails or delays the fund bots' tick.
- **CLI** (`qlab optionsbot ...`, wired like `qlab stockbot` in `qlab/cli.py`, a broken package never stopping other
  commands): `status` (stage, books, open puts, values, leads, last phases, alerts, clean count), `tick`,
  `run-phase PHASE [--dry-run]` (inside its window only; `--dry-run` at any time on a copy of the ledger and the inputs
  folder, printing the messages, sending nothing), `resume --owner-yes BOOK`.
- **Config** `config/optionsbot.yaml`: `stage: shadow`, `first_session: 2026-12-07`, `feed: indicative`, and per card:
  `id`, `card` path, `params` (must equal the card's YAML `params` exactly: checked at load; a mismatch means no new
  sales and one alert), `checkpoint_t`, the kill-rule numbers, `proven: false`. Neighbours are read from the card's
  `neighbors` list.
- **Behaviour fingerprint** (as `qlab/stockbot/fingerprint.py`): a sha of `decide` on a fixed made-up set of sessions,
  chains and states, stored in the config; if the code's behaviour changes, no new sales and one alert.

## 11a. Where the cards decided against an earlier draft of this page (2026-12-05)

- Every message says **PAPER**, SHADOW and UNPROVEN in the bot's own text (O01 rule 12), not only through the notifier.
- A chosen expiry date that is not a session on the exchange calendar fails closed for that book ("the calendar and the
  chain disagree", the cards' rule 11).
- A suspended book's control holds no shares (O01, "Suspension").
- Adjusted SPY options (a root other than exactly `SPY` for the underlying) stop new sales and close the open put at the
  next usable quote, with an alert (the cards' rule 10, "Corporate actions").

## 12a. The Python interface the tests use

- `qlab/optionsbot/feed.py`: `class FeedError(RuntimeError)`; the live `AlpacaProvider`; tests pass any object with
  these methods (each raises `FeedError` when the read fails):
  - `spy_minute_bars(session, end) -> list[dict]`: SPY's one-minute bars of `session` (SIP, raw) that end by `end`,
    each `{"t": start time (UTC ISO string), "o", "h", "l", "c", "v"}`;
  - `spy_bar_close_at(ts) -> float | None`: the close of SPY's one-minute bar whose minute contains `ts`;
  - `spy_official(session) -> {"o": float, "c": float} | None`: the session's official open and close;
  - `chain(session, strike_gte, strike_lte, exp_gte, exp_lte) -> dict`: OCC symbol -> the raw snapshot dict as Alpaca
    returns it (`latestQuote` with `bp`, `ap`, `bs`, `as`, `t`; other keys ignored), all pages merged;
  - `snapshots(symbols) -> dict`: the same shape for the named contracts;
  - `option_trades(symbol, start, end) -> list[dict]`: `{"t", "p", "s"}`;
  - `tbill(session) -> float | None`: the annual rate (decimal) on `session` or the last session before it;
  - `spy_dividend(session) -> float`: SPY's cash dividend a share with ex-date `session`, else 0.0.
- `qlab/optionsbot/config.py`: `load(path=None) -> OptionsBotConfig` with `.stage`, `.first_session`, `.books` (a list
  of `BookSpec`, baselines and neighbours, in the order of section 1), `.cards` (per card: id, card path, params, kill
  numbers, `checkpoint_t`); `OptionsBotConfigError` for a bad file.
- `qlab/optionsbot/bot.py`: `BotPaths(root)` (`state_db`, `inputs` folder; `BotPaths.live()` is `var/optionsbot`) and
  `OptionsBot(cfg, paths, notifier, provider=None)` (`None` means `AlpacaProvider`) with:
  - `plan(now) -> list[(session, phase, "run" | "skip")]`, `run_due(now) -> dict`, `run_phase(session, phase, now) ->
    dict` (refused outside its window), `close()`;
  - `book_state(book) -> {"cash", "put", "shares", "value", "suspended"}`;
  - `fills(session=None) -> list[{"session", "book", "phase", "step", "symbol", "side", "n", "price", "fees"}]` (assigned
    and expired puts appear with `step` "assigned" / "expired" and price = strike / 0.0; share sales with step
    "shares_sold");
  - `phase_status(session, phase) -> str | None` ("DONE", "SKIPPED", "FAILED" or `None`);
  - `session_clean(session) -> bool | None`; `alerts(session=None) -> list[{"session", "cause", "severity", "title"}]`;
  - `cycles(book) -> list[{"start", "end", "book_ret", "control_ret", "lead", "cost"}]`.
- The notifier is any object with `send(severity, title, body="", fields=None)` (as `qlab.stockbot.cli.PrintNotifier`).

## 13. The data fence (`qlab/data/minute.py`): additions only, on the owner's yes (`APPROVED.md` section 2)

- `_PATH` also admits exactly: `/v1beta1/options/snapshots/<TICKER>` (the chain; the path's ticker must pass
  `_SYMBOL`), `/v1beta1/options/snapshots` and `/v1beta1/options/trades` (both with `symbols`).
- For the two option paths that take `symbols`, every listed symbol must be an OCC option symbol
  (`[A-Z]{1,6}[0-9]{6}[CP][0-9]{8}`); the existing stock paths keep their ticker check.
- Still refused (tests): every trading path and host, including `/v2/options/contracts`, `/v2/orders`,
  `/v2/positions`, `/v2/positions/<x>/exercise`, `/v2/positions/<x>/do-not-exercise`, `/v2/account`; any other
  `/v1beta1/options/...` path (bars, quotes, latest, meta) until a later yes; paths with `..` or extra segments.
- The host stays `DATA_HOST`; redirects stay refused; keys stay unprinted.

## 14. Tests that must pass before it runs

1. **Engine** (section 4): every function on hand-made inputs, including holidays (a Friday holiday, Thanksgiving, an
   early close), the TAF date, fee rounding, IV clamping, a known Black-Scholes value, the strike slack, ties, OCC
   parsing errors.
2. **Decide**: each card's steps on hand-made chains: the roll day (close-out then sale), hold days, a sale session
   with no usable quote, a close-out with no usable quote (no sale), `n = 0`, suspension, the owner's exits
   (neighbour `O01.n4`), O02's weekend sale (expiring Monday), the 5-day limit.
3. **Look-ahead scramble**: changing anything stamped after the decision moment plus 5 seconds (quotes, bars after
   15:30) never
   changes a decision.
4. **Bookkeeping**: expiry assigned and expired, the next open's sale, marks carried, interest and dividends, the
   control's re-set and its value, cycles and leads.
5. **Phases**: times on full days, early closes, after holidays and across daylight saving; a missed decision skipped,
   never chased; catch-up after a long sleep; idempotency (each phase twice gives the same ledger and the same
   messages once); quiet windows.
6. **Fail closed**: each cause in the cards' rule 11 gives no sale for that book, one logged reason and one alert.
7. **Self-check**: a planted difference is caught; a matching replay passes.
8. **Kill rules**: each threshold, sent once when it starts; suspension and `resume`.
9. **Runner and tick**: the fund tick only starts the run and is never failed by it; the lock; the budgets.
10. **Fence**: section 13, both ways.
11. **Messages**: fixed texts for a replayed day with a fake notifier; every message says SHADOW and UNPROVEN.
12. **The whole suite** passes.
