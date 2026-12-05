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
