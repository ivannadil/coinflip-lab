# Strategy registry

Generated from the ledger by `qlab research status`. Do not edit by hand.

| Id | Hypothesis | Family | Status | Decided by |
|---|---|---|---|---|
| H001 | Hold SPY overnight only (close to next open) | overnight_risk_transfer | REJECTED | failed G2, G4, G5, G7, G8, G9 |
| H002 | Hold SPY overnight only after a down day | overnight_risk_transfer | REJECTED | failed G2, G3, G4, G5, G8, G9 |
| H003 | Turn of the month in SPY (last session plus first three) | month_payment_cycle | REJECTED | failed G3, G8, G9 |
| H004 | Lean against month-end rebalancing by balanced funds (SPY vs IEF) | rebalancing_flows | SHADOW | promoted to shadow as h004_month_end_rebalancing_flow_v1 (20% of virtual capital; halve at 10.2% drawdown, suspend at 13.0%) |
| H005 | Own SPY from the close before a scheduled FOMC announcement to the close of that day | event_risk_premium | REJECTED | lockbox failed L1, L2 |
| H006 | FOMC announcement day, only when VIX is above its one-year median | event_risk_premium | REJECTED | failed G2, G8, G9 |
| H007 | Own long Treasuries (TLT) for the last three sessions of the month | bond_index_flows | SHADOW | promoted to shadow as h007_month_end_treasuries_tlt_v1 (10% of virtual capital; halve at 7.0% drawdown, suspend at 9.9%) |
| H008 | Buy SPY after a sharp three-day fall and hold three sessions | liquidity_provision | REJECTED | failed G2, G8, G9 |
| H009 | Hold the three strongest sector funds from D-10 to D-5 before month-end | month_payment_cycle | REJECTED | failed G2, G5, G7, G8, G9 |
| H010 | Own SPY during monthly option-expiration week | options_hedging | REJECTED | failed G2, G3, G5, G8, G9 |
| H011 | Own SPY on the session before a market holiday | calendar_behavioural | REJECTED | failed G2, G3, G5, G8, G9 |
| H012 | Hold gold (GLD) overnight only | overnight_risk_transfer | REJECTED | failed G2, G4, G5, G8, G9 |
| H013 | Own SPY into CPI and payrolls releases | event_risk_premium | REJECTED | failed G2, G3, G5, G7, G8, G9 |
| H014 | Buy the day's losers at 15:30 and sell at the close (single stocks) | liquidity_provision | AWAITING_DATA | card registered |
| H015 | First half-hour return predicts the last half-hour (SPY) | options_hedging | AWAITING_DATA | card registered |
| H016 | Hold stocks November to April only | calendar_behavioural | INSUFFICIENT_DATA | card registered |
| H017 | Own SPY from a close below its lower Bollinger band until a close back at the middle line | liquidity_provision | REJECTED | failed G2, G8, G9 |
| H018 | Own each sector fund from a close below its own lower Bollinger band until a close back at its middle line | liquidity_provision | REJECTED | failed G2, G3, G8, G9 |
| H019 | Own SPY for the next session when a declining-weight sum of its last four daily returns is negative | liquidity_provision | REJECTED | failed G8, G9 |
| H020 | Own SPY from the next open to the next close after a down day on unusually high volume | liquidity_provision | REJECTED | failed G2, G3, G4, G5, G8, G9 |
| H022 | Hold each of five asset-class funds only while it is above its ten-month average | trend_following | REJECTED | failed G3, G8, G9 |

Trials recorded so far: 79 (every backtest run counts).
Lockbox looks used: 3.
