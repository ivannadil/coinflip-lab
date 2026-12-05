# The first read of options data (Saturday 2026-12-05, early morning Pacific)

Paper only. This is the first time anyone in the lab opened options data. It happened after cards O01 and O02 were
committed (02eb45f) and clarified (6e2113a), so nothing here could shape a rule. It is an implementation check on one
snapshot, not a backtest: no profit or loss was computed and nothing was booked.

**How.** A script in the session's scratch folder used the options bot's own provider (branch `options-bot`,
`qlab/optionsbot/feed.py`) through the lab's data fence, on Alpaca's data host, with the free indicative feed. Five
requests in all. Covered by the owner's yes of 2026-12-04 (APPROVED.md, section 2). No key was printed.

**What came back.**
- SPY's one-minute bars for Friday 2026-12-04 up to 15:30 New York: 360 bars. The reference price (the bar ending at
  15:30) was $726.35. SPY's official open and close that day: $734.11 and $728.08.
- The put chain for strikes 0.93 to 1.01 times the reference and expiries up to 45 days ahead: 707 contracts in one
  page, 510 KB of raw JSON. Every contract had the standard root `SPY`. Listed expiries: every weekday from 2026-12-04
  to 2026-12-18, then 12-24, 12-31, 2027-01-08 and 2027-01-15.
- Every contract had a quote. The stamps ran from 16:11:53 to 16:14:59 New York on Friday, the end of trading in
  non-expiring SPY options. A read on a closed day cannot tell whether the free quotes are delayed; Monday's first
  decision will (each decision stores every quote's stamp).
- 48 snapshots had no greeks (Alpaca gives none for contracts expiring that day; the bot computes its own delta).
- **The free quotes are visibly altered.** One bid was $4.059. SPY options trade in whole cents (SEC Release 34-87681),
  so that price cannot be a real quote. This matches Alpaca's own words ("randomized a bit") and is why every fill is
  also checked against the contract's delayed trades.
- The trades endpoint: 1,174 trades of the 2026-12-07 726 put between 15:20 and 15:40 on Friday, at $2.62 to $4.02.
- By symbol, the same put's last quote was $2.95 bid, $3.00 ask (55 and 155 contracts).

**What each book would have chosen on those last quotes** (a what-if with the decision moment set just after the last
quote stamp; Friday is O01's sale day):

| Book | Contract | Bid | Spread |
|---|---|---|---|
| O01 (weekly, at the money) | SPY 2026-12-11 726 put | $6.88 | $0.06 |
| O01.n1 (2% below) | 2026-12-11 711 put | $2.96 | $0.07 |
| O01.n2 (5% below) | 2026-12-11 690 put | $0.96 | $0.07 |
| O01.n3 (monthly) | no sale: Friday 12-04 is not the monthly expiry session | | |
| O01.n4 (the owner's exits) | as O01 | $6.88 | $0.06 |
| O02 (one session, at the money) | SPY 2026-12-07 726 put | $2.95 | $0.05 |
| O02.n1 (1% below) | 2026-12-07 719 put | $1.16 | $0.03 |
| O02.n2 (2% below) | 2026-12-07 711 put | $0.36 | $0.01 |
| O02.n3 (two sessions) | 2026-12-08 726 put | $4.059 | $0.04 |
| O02.n4 (no sale before a weekend) | no sale: Friday | | |

Every choice matches its card's rules. The spreads were quoted after the close (16:14) and are wider than the cent the
cards hoped for; at a 5-cent spread O02's round trip costs about $5 a contract, above its kill rule K's flag (0.0048% of
the notional, about $3.50) and below "owner decides" (0.0095%, about $6.90). Rule K reads the median of 50 cycles from
the bot's own 15:45 quotes, so this one after-hours look decides nothing.

## The dry run of a whole day on a copy (Saturday 2026-12-05, about 01:30 Pacific, after the merge)

The merged bot's own code ran all four phases of Friday 2026-12-04 on a throwaway copy (a temporary folder, deleted
afterwards; the live `var/optionsbot/` was not touched), with Alpaca's real data through the fence and the first
session set to 2026-12-04 for the copy only. The clock was set to 16:15:30 New York for the decision, just after the
day's last option quotes, so that the decision could read them; the close at 16:20:30 and the check at 16:50:30.
Messages were printed, not sent. An implementation check of the live path, not a result: one session, nothing kept.

- All four phases DONE; the session clean; no alert.
- O01 sold the 2026-12-11 726 put at $6.88 (fees $0.08); O02 the 2026-12-07 726 put at $2.95 (fees $0.07); the
  two-session neighbour the 2026-12-08 726 put at the altered bid of $4.059. Marks at the mid: $6.91 and $2.98.
- The controls held 45.46 and 42.52 SPY shares (the puts' deltas, about 0.45 and 0.43). They show a gain of about
  $24 only because this dry run's decision came after the close: they bought at SPY's 16:14 bar and were valued at the
  16:00 official close. In live running the decision is at 15:45, before the close.
- Both fills passed the fill check against the contracts' trades. The weekly summary (Friday is the week's last
  session) listed every book, neighbour and control, the comparison at the other control costs, the fill checks and
  "Clean sessions: 1 of 1".
- The decision message, as it would have gone to Discord:

      Options bot [SHADOW]: decisions at 15:45, 2026-12-04
      O01 UNPROVEN, the weekly put:
        sold 1 SPY put, strike 726, expiring Fri 11 Dec, at $6.88 (the bid): a credit of $688.00 (the week's last session)
        fees $0.08
      O02 UNPROVEN, the one-session put:
        sold 1 SPY put, strike 726, expiring Mon 7 Dec, at $2.95 (the bid): a credit of $295.00 (every session is a sale session)
        fees $0.07

      PAPER trading, SHADOW stage: no order was sent anywhere.
      O01 and O02 are UNPROVEN: judged only forward, in shadow, against a control.
