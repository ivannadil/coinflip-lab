# The options bot (cards O01 and O02): an operator's page

Written 2026-12-05 for the build of `research/drafts/options-1/SPEC.md`. **Paper only, stage shadow.** The bot records
decisions and would-be fills. It cannot place an order: it has no order code, and the data fence
(`qlab/data/minute.py`) refuses every trading path and host. Its only network calls are Alpaca's market-data host and
the lab's Discord webhook. Both cards are labelled **UNPROVEN**; only the owner can change that.

The rules come from the cards, `research/drafts/options-1/O01-weekly-cash-secured-put.md` and
`O02-one-session-put.md`. Where this page and a card differ, the card wins.

## 1. What it is

Two cards, each run as a **book** of pretend money ($100,000), plus each card's four declared neighbours (also
$100,000 each), plus one **control** per book: twenty books in all.

| Book | What it does |
|---|---|
| `O01` | Sells one at-the-money SPY put at 15:45 New York on the week's last session, for next week's last expiry; buys it back at 15:45 on its expiry day |
| `O01.n1`, `O01.n2` | The same, 2% and 5% below SPY's price |
| `O01.n3` | The monthly put (Cboe PUT's design): sold on the monthly expiry session for next month's |
| `O01.n4` | The owner's exits: take profit when the ask is at most half the sale price, stop when it is at least twice it |
| `O02` | Sells one at-the-money SPY put every session at 15:45 that expires at the next session; buys it back at 15:45 then |
| `O02.n1`, `O02.n2` | The same, 1% and 2% below SPY's price |
| `O02.n3` | The put two sessions ahead, so it sells every other session |
| `O02.n4` | No sale before a weekend or a holiday |
| `<book>.control` | Holds SPY shares equal to its book's market exposure (the put's Black-Scholes delta x 100 x contracts), the rest in T-bills |

Words: a **put** is the right to sell 100 SPY shares at the **strike** until the **expiry**. Selling one pays a
**premium**; the book keeps all its cash, so it can always pay for the shares (**cash-secured**). **Assignment** is
when the put's owner uses that right and the seller must buy the shares. A **cycle** runs from one sale-session
decision to the next. The **lead** is the book's cycle return minus its control's.

Only the two baselines (`O01`, `O02`) post daily messages and have kill rules. Neighbours and controls show in the
weekly summary.

## 2. The day (New York time; the exchange calendar decides sessions and early closes)

| Phase | Full day / 13:00 close | What |
|---|---|---|
| `OPEN_BOOK` | 09:50 / 09:50 | Sell any shares an assignment left, at the official open, paying 1.5 bp. Nothing else |
| `DECIDE` | 15:45 / 12:45, window ends 15:55 / 12:55 | Read the inputs once, store them, decide every book, book the fills |
| `CLOSE_BOOK` | 16:20 / 13:20 | Expiry and assignment of puts still open on their expiry day, marks, the controls' re-set, interest, dividends, daily values, kill rule A, the day's message |
| `CHECK` | 16:50 / 13:50 | The nightly self-check, the fill check, cycles and leads, kill rules C, K, X, E, F, checkpoints, the weekly summary |

- Each phase runs once per session. Running it again changes nothing.
- **A missed `DECIDE` is never made late.** After 15:55 it is recorded `SKIPPED`, the session is not clean, and the
  books keep what they hold. A put that reaches its expiry is then expired or assigned at `CLOSE_BOOK`.
- **Catch-up.** The bookkeeping phases run later for every session the Mac slept through, oldest first. The messages
  of those sessions go out as one summary.
- **Today's decision first.** After a sleep, today's decision runs before older bookkeeping. If yesterday's close is
  not booked yet, the books still close out and exit but sell nothing that session (their value and kill rules are
  not known yet). The bookkeeping then catches up in order.
- **Quiet windows.** No bookkeeping starts inside the fund bots' order windows, the stock bot's decision run-up, or
  from 15:30 to 15:55 (this bot's own run-up and window).
- **First session**: `config/optionsbot.yaml` `first_session: 2026-12-07`. If the start slips, set it to the real
  first session before that day: otherwise the sessions before the start are caught up as skipped decisions.

## 3. What a decision reads, once, and keeps

Once, at the decision (15:45; 12:45 on an early close), through `qlab.data.minute._get` only:
1. SPY's one-minute bars that end by 15:30 (asked for up to 15:29:59; three tries in all). The **reference price** is
   the close of the bar ending at 15:30; else the latest bar ending after 15:20; else none, and nothing is sold.
2. SPY's put chain (`feed=indicative`, strikes 0.93 to 1.01 times the reference, expiries from today to 45 days on,
   every page), and by symbol any open put the chain did not return. Three tries in all.
3. The T-bill rate of the previous session, from `data/cache/daily/_IRX.csv.gz` (read only).

The **decision moment** is when these reads have all returned (the cards' clarification of 2026-12-05; the cards
first said "when the chain request is sent", which would have rejected a live quote stamped while the request was in
flight). A quote is usable if it is stamped from 20 minutes before the moment up to **5 seconds after it** (the
allowance for Alpaca's clock against the Mac's, `engine.CLOCK_ALLOWANCE`); one stamped later is never read.

All of it, with every raw answer, is stored in `var/optionsbot/inputs/<YYYY-MM-DD>.json.gz`; its sha256 goes in the
ledger. The decision itself is computed from that file, and the nightly self-check replays it from the same file.

## 4. Fail closed

A book sells nothing that session, with the reason logged and one alert a day, when: the reference bar is missing;
the chain fails three times; no expiry or strike fits; the chosen quote is not usable (older than 20 minutes, stamped
more than 5 seconds after the decision moment, crossed, too small, or a bid under a cent); the calendar and the chain
disagree about an
expiry; the configuration differs from its card; the decision code changed since its fingerprint was sealed; the
previous close is not booked; or SPY's options look adjusted (a non-standard root such as `SPY1` in the chain: then
open puts are also bought back). A close-out still runs when its own quote is usable. If the expiring put cannot be
bought back, nothing is sold that day. "One contract does not fit" is said once, when it starts. A ledger that cannot
be read stops the run, and the runner says so once a day.

## 5. Money

- Sales fill at the stored bid, buy-backs at the stored ask. Fees per contract (Alpaca, 2026-11-17): ORF $0.015, OCC
  $0.025, CAT $0.0003 on every fill; SEC 0.0000206 x the sale's value on sales; FINRA TAF $0.00329 on sales from
  2027-01-01. Each fee type is summed per book per day and rounded up to the cent.
- A book's value = cash - 100 x contracts x the put's mark + assigned shares x SPY's official close. The mark is the
  put's mid at 16:20 (stamped 15:50 to 16:20); without one the last mark is carried and the session is not clean.
- All cash earns the T-bill rate (rate x calendar days / 360), from the second session.
- The control trades at the close of SPY's one-minute bar holding the put's quote time, paying half a cent a share.
  Assigned shares count one for one in it. A suspended book's control holds no shares, even while its put's buy-back
  keeps failing (card O01, "Suspension").
- **SPY's dividends** go to every book and control that held SPY at the previous close, booked at the ex-date's
  close. The record is the lab's daily SPY file (`data/cache/daily/SPY.csv.gz`, column `dividend` on the ex-date's
  row; read only). The fund tick's POST_CLOSE refreshes that file from 10 minutes after the close, so it normally has
  the session by CLOSE_BOOK. If it does not yet, the session's dividend is **unknown**, never 0: every later
  bookkeeping phase looks again, and once the file has it, it is booked as of its ex-date (the ledger adds events up
  in time order, and the daily values from then on are raised to match), with one alert that it came late. A session
  the file has with no dividend is booked as 0 and looked at again for ten sessions, because the file can show a
  session's bar before its dividend (it did on 2026-12-18): an amount that appears then is booked the same late way,
  and the cycles that ended since are worked out again. Alpaca's corporate actions are only a first guess (asked for from the
  ex-date to 92 days on, as Alpaca's interval runs on the payable date, and matched on the ex-date); one alert says so
  when they disagree with the file.
- The weekly summary also shows each baseline against its control at the lab's 1.5 bp and at no cost (description
  only, as O01 asks), and how many decisions found a bid below the put's intrinsic value (early assignment is counted,
  never simulated).

## 6. The ledger and the files (`var/optionsbot/`)

- `state.db` (SQLite): phases, every change to every book as an event (so a late phase still adds up in time order),
  decisions with the state they were given, inputs and their sha256, daily marks, cycle boundaries, cycles, fill
  checks, checkpoints, alerts, messages, clean sessions, flags (suspensions, active kill rules), incidents.
- `inputs/<day>.json.gz`: each decision's inputs. This is also the start of a forward archive of SPY put quotes,
  which Alpaca does not keep.
- `lock`, `last_start.json`, `last_finish.json`; the run log is `var/logs/optionsbot.log`.

## 7. Kill rules (baselines only; numbers in `config/optionsbot.yaml`, each citing its card)

| Rule | Reads | Flag | Owner decides | Suspends |
|---|---|---|---|---|
| A | fall from the peak of the daily value in excess of cash, since the start or the last `resume` | 9% | 18% | 27% |
| C | sum of cycle leads ended in the last 60 / 252 sessions | below -4% / -8% | below -6% / -12% | |
| K | median cycle cost of the latest 50 cycles (from the 50th) | O01 above 0.024%, O02 above 0.0048% | O01 above 0.048%, O02 above 0.0095% | |
| X | failed fill checks among the latest 100 checked fills | more than 10 | more than 25 | |
| E | a skipped, late or fail-closed decision, a carried mark, a failed fill-check read, a self-check difference | the session is not clean | | |
| F | a forward-test retire condition (t at or below -2 at a checkpoint; t below 0 at the third; the tenth without proof) | | the owner decides | yes |

Each is said when it starts, not every day it lasts. **Suspended** means exits only: the open put is bought back at
the next usable quote, nothing is sold, the control holds no shares, until `qlab optionsbot resume --owner-yes BOOK`.

## 8. The nightly self-check, the fill check, the forward test

- **Self-check** (`CHECK`): every book's decision is replayed from its stored inputs file and its stored state; the
  actions, prices, sizes, fees and cash must match the booked fills to the cent; the file's sha256 must match; no
  quote used may be stamped more than 5 seconds after the decision moment and no stored bar may end after 15:30. A
  difference is an alert, an incident and a session that is not clean.
- **Fill check**: each option fill against the contract's trades from 5 minutes before to 5 after its quote time. A
  sale passes at or below the highest trade, a buy at or above the lowest; no trade is "unchecked". It never changes a
  fill. The free trades may themselves be modified, so it catches only gross errors.
- **Forward test**: every 252 sessions (at most ten checkpoints), the Newey-West t of the baseline's cycle leads and
  the neighbours' agreement. Proof needs t of 2.84 (O01) or 3.64 (O02) with agreement; the label stays UNPROVEN until
  the owner decides. At the published premium this takes decades (the cards' arithmetic); costs and plumbing show
  within weeks.

## 9. Discord (every title "Options bot [SHADOW]"; the lab's notifier adds PAPER; every message names the UNPROVEN cards)

- After `DECIDE`: per baseline, what it bought back and sold ("SPY put, strike 725, expiring Fri 11 Dec"), the price,
  the credit or debit, the fees and the reason; "no change" on a hold day; any fail-closed reason.
- After `CLOSE_BOOK`: per baseline, the open put and its mark, the book's and its control's value and change, the
  lead since the start, SPY's close, expiries and assignments.
- After `OPEN_BOOK`, only when shares were sold.
- On the week's last session: the week's summary (SPY over the week and since the first close, every book and
  control, cycles, leads, costs, fill checks, kill rules, clean sessions).
- Alerts: separate, at most one per cause per day. After a sleep: one summary.

## 10. Its own process

The fund tick (`qlab/live/tick.py`, every 2 minutes) calls `_options_bot` right after the stock bot. It only looks,
read-only, at whether a phase is due, and if one is, starts `qlab optionsbot tick` as a separate process and returns
at once. That process takes `var/optionsbot/lock`, starts no bookkeeping after 10 minutes, is stopped after 25, and a
later tick kills a run stuck for 30 minutes of awake time (only if it really is an options-bot run). A failure in any of
this is logged and alerted once a day and never fails or delays the fund bots.

## 11. Commands (`Q` = `.venv/bin/python -m qlab.cli`)

    Q optionsbot status                    # stage, cards, books, open puts, values, leads, kill rules, phases, alerts
    Q optionsbot run-phase PHASE           # only inside the phase's window
    Q optionsbot run-phase PHASE --dry-run # at any time, on a copy of the ledger and inputs; prints, sends nothing
    Q optionsbot resume --owner-yes O01    # lifts a suspension (only on the owner's word); rule A restarts its peak
    Q optionsbot tick                      # one run of whatever is due (the fund tick starts it)

The evening review (`prompts/evening-review.md`, step 6; weekdays about 16:25 New York, so between CLOSE_BOOK and
CHECK on a full day) runs `Q optionsbot status`, reads the day's options-bot messages in
`var/logs/notifications.jsonl` and puts the cards in the evening note; it never runs the other commands.

## 12. Where the build had to choose (the SPEC was silent or the card spoke)

- Kill rule A reads the daily value **in excess of cash** (the cards: "read on the book's net return in excess of
  cash"); the SPEC's table says "the daily value".
- A suspended book's buy-back and the buy-back when SPY's options look adjusted are recorded with step `close_out`
  (the SPEC's list of steps has no other name for them).
- The control: when a put ends by expiry or assignment its exposure goes to zero at the official close, and assigned
  shares are bought at the official close; when a skipped decision leaves a put open, the control keeps its shares.
- A cycle boundary is a decision that ran on a sale session with the book all cash after its close-out; the night
  between the boundary and that evening's close is counted in the next cycle (the same for book and control). An
  ex-date's dividend counts in that day's boundary, as SPY's price went ex that morning, so `CHECK` waits until the
  dividend is known, and each `CHECK` waits for the one before it, so cycles close in order.
- The day's fees are split between the buy-back (its own fees) and the sale (the rest), for the cycle costs and the
  fill list.
- Sales wait for the previous session's close (and a checkpoint's check, and the open when the book holds assigned
  shares) to be booked.
- Kill rule F covers the forward test's retire conditions. The cards' tombstone conditions (penny quotes ending, SPY's
  weekly expiries ending, a change of settlement or style, Alpaca's free feed dropping SPY options, the owner's yes
  withdrawn) are not detected by the bot, except adjusted SPY roots; the owner decides those.
- Interest on a dividend booked late starts from its booking (a few cents at most).
