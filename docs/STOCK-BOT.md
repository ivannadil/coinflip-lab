# The stock bot (league 4's daily bot): specification

Written 2026-11-29, about 22:45 Pacific, on the owner's instructions (`research/drafts/league-4/APPROVED.md`, the last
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
| `DECIDE` | 15:47 / 12:47 | Build the live panel with today's bars up to 15:30 (12:30), run each rule, take its holdings for tonight (`N[today]`) and the closing trades they imply, post the decisions |
| `CLOSE_BOOK` | 16:20 / 13:20 | Book the would-be fills at today's official close (daily bar `c`), mark every position, post fills and the day's P&L |
| `REFRESH` | 16:40 / 13:40 | Store today's complete daily bars and 15-minute bars for the keys the bot needs, in the bot's own cache |

A phase runs once per session; re-running it changes nothing (idempotent). A phase that was missed (Mac asleep) is not
run late for decisions (`DECIDE` after 15:58 is skipped and logged, never chased); bookkeeping phases (`OPEN_BOOK`,
`CLOSE_BOOK`, `REFRESH`) catch up later that day or the next. All times come from the exchange calendar and New York
time, never the Mac's own time zone.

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
whether the rule beats chance live.

## 7. Discord (the existing webhook; every message labelled PAPER and SHADOW)

- After `OPEN_BOOK`: "Stock bot (shadow): sold at the open: ...", with prices, when there were sales.
- After `DECIDE`: one message per rule: buys and sells for the close, with each key's ticker, the reason in a few
  words (for example "fell most against its sector over trading hours"), and the number held after the close; "no
  change" days get one short line.
- After `CLOSE_BOOK`: fills at the close with prices; today's P&L per rule and for its control twin; positions held.
- Alerts (fail closed, errors, missed phases) as separate messages, at most one per cause per day.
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
7. The whole test suite passes.

## 9. Commands

- `qlab stockbot status`: stage, rules, positions, last phases, alerts.
- `qlab stockbot replay YYYY-MM-DD`: run all four phases for a past session from cached data, print the messages, send
  nothing.
- `qlab stockbot run-phase PHASE [--dry-run]`: run one phase now (the tick calls the same code).
- `qlab stockbot promote-to-paper`: refused unless ten sessions have run in shadow with matching replays, and the owner
  says so.
