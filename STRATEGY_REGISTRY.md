# Strategy registry

Generated from the ledger by `qlab research status`. Do not edit by hand.

| Id | Hypothesis | Family | Status | Decided by |
|---|---|---|---|---|
| D01 | Each session buy the four top-200 stocks that fell most against their sector fund over the last five sessions, and hold each for five sessions | liquidity_provision | REJECTED | league 4 round 1: failed beat its coin-flip twins |
| D02 | Buy top-200 stocks above their 200-session average after a two-session RSI of 5 or less, in the closing auction; sell at the first close above the 5-session average or after ten sessions | liquidity_provision | REJECTED | league 4 round 1: failed beat its coin-flip twins |
| D03 | Buy a quarterly dividend payer in the closing auction five sessions before its ex-dividend date, and sell it at the close of the last session before that date | dividend_demand | REJECTED | league 4 round 1: failed beat its coin-flip twins |
| D04 | Each night hold the 20 top-200 stocks with the highest average overnight return over the last 21 nights, bought in the closing auction and sold in the next opening auction | night_day_clientele | REJECTED | league 4 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| D05 | New idea. Each session buy the four top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for five sessions | liquidity_provision | REJECTED | league 4 round 1: failed beat its coin-flip twins |
| D06 | Second try for D04. Each night hold the 20 top-200 stocks with the highest average overnight return over the last 252 nights, bought in the closing auction and sold in the next opening auction | night_day_clientele | FAILED_FINAL | league 4 final: failed made money after costs, made money at double cost, t of at least 2 |
| D07 | Second try for D01. Each session buy the four top-200 stocks whose five-session fall against their sector fund is largest in units of their own residual volatility, and hold each for five sessions | liquidity_provision | REJECTED | league 4 round 2: failed beat its coin-flip twins |
| D08 | Second try for D03. Buy a quarterly dividend payer in the closing auction ten sessions before the ex-dividend date predicted from its own past ex-dates, and sell it at the close of the last session before the actual ex-date, after at most ten sessions | dividend_demand | FAILED_FINAL | league 4 final: failed beat its coin-flip twins, t of at least 2 |
| D09 | Second try for D05. Each session buy the two top-200 stocks that fell most against their sector fund during trading hours over the last five sessions (the nights left out), and hold each for ten sessions | liquidity_provision | FAILED_FINAL | league 4 final: failed beat its coin-flip twins, t of at least 3 |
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
| H021 | Own SPY from the close before monthly option expiration to the opening auction of expiration day | options_hedging | REJECTED | failed G2, G5, G7, G8, G9 |
| H022 | Hold each of five asset-class funds only while it is above its ten-month average | trend_following | REJECTED | failed G3, G8, G9 |
| H023 | Own SPY in the even weeks of the FOMC cycle | event_risk_premium | REJECTED | failed G9 |
| H024 | After an FOMC announcement day on which long Treasuries rose, own TLT for the next 15 sessions | post_announcement_drift | REJECTED | failed G2, G3, G4, G5, G7, G8, G9 |
| H025 | Own SPY in the session before a CPI or payrolls release and through the night of the number, out at the next open (the owner's "day of") | event_risk_premium | REJECTED | failed G2, G3, G5, G8, G9 |
| H026 | Own the three sector funds closest to their 52-week highs, each month's pick held for six months | trend_following | REJECTED | failed G2, G3, G8, G9 |
| H027 | Own long Treasuries (TLT) in the session before a scheduled FOMC announcement, out at that session's close | event_risk_premium | REJECTED | failed G2, G5, G8, G9 |
| H028 | Own SPY in the session before a CPI or payrolls release, out at that session's close (the owner's "day before") | event_risk_premium | REJECTED | failed G2, G3, G4, G5, G7, G8, G9 |
| H029 | Own SPY from the open to the close on sessions when a model risk-control fund must buy because an old volatile day leaves its window | rebalancing_flows | REJECTED | failed G2, G3, G4, G5, G7, G8, G9 |
| H030 | After a large fall in SPY's day session, own EFA from that close to the next open (Europe trades in between) | lead_lag | REJECTED | failed G2, G8, G9 |
| H031 | Own SPY over the session after the mid-month payday (bought at the payday close, sold at the next close) | month_payment_cycle | REJECTED | failed G2, G6, G8, G9 |
| H032 | Own SPY over the sessions between the last sale that settles before a quarterly tax date and the tax date's close | month_payment_cycle | REJECTED | failed G2, G3, G4, G5, G6, G7, G8, G9 |
| H033 | Own SPY from the opening auction to the close on VIX settlement Wednesdays | options_hedging | REJECTED | failed G2, G3, G4, G5, G7, G8, G9 |
| H034 | Own SPY on the sessions within seven days of each new moon, cash around full moons | calendar_behavioural | REJECTED | failed G3, G8, G9 |
| H035 | Each month, split capital between SPY and IEF by an equal-weight vote of two cross-asset signals (credit and the T-bill rate) | forecast_combination | REJECTED | failed G3, G8 |
| H036 | Each month, hold the three sector funds with the highest walk-forward combination forecast built from all nine sectors' last-month returns | forecast_combination | REJECTED | failed G2, G3, G8, G9 |
| H037 | Own a top-200 stock from five sessions before its predicted earnings report through the session that carries the report | event_risk_premium | REJECTED | failed G2, G3, G5, G8, G9 |
| H038 | Own SPY, but step aside for a month after a 10% gain or a 5% loss from the price paid | trend_following | REJECTED | failed G3, G8, G9 |
| H039 | Hold 7-10 year Treasuries (IEF) while the 10-year minus 3-month yield spread is positive, T-bills otherwise | carry | REJECTED | failed G1, G3, G8, G9 |
| H040 | Sell a monthly at-the-money SPY put (modelled from SPY and VIX), but only while SPY is above its ten-month average | volatility_risk_premium | REJECTED | failed G1, G3, G8, G9 |
| H041 | A fixed equal-risk stack of this week's three backtestable cards (H038, H039, H040) | forecast_combination | REJECTED | failed G3, G8 |
| H042 | Stack 1: a fixed equal-risk stack of the eleven ALIVE and WEAKENED cross-asset fund signals whose data the lab holds | forecast_combination | REJECTED | failed G3, G9 |
| H043 | Stack 2: a fixed long-short, beta-neutral stack of six published stock signals and three new ones on the monthly top 200 | forecast_combination | REJECTED | failed G2, G3, G4, G5, G6, G7, G9 |
| H044 | Stack 3: own five equity index funds from November to April only (the Halloween effect), cash from May to October | calendar_behavioural | REJECTED | failed G3, G9 |
| L01 | Own SPY in the last half hour when the first half hour (from the previous close) was up | options_hedging | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L02 | Own SPY after it breaks above a volatility band drawn from the open, checked every half hour | intraday_momentum | REJECTED | league 1 round 1: failed made money at double cost, beat its coin-flip twins |
| L03 | Own QQQ in every minute that follows a close above the session's VWAP | intraday_momentum | REJECTED | league 1 round 1: failed made money after costs, made money at double cost |
| L04 | Buy SPY when it is well below the session's VWAP and sell when it gets back to VWAP | liquidity_provision | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L05 | Own QQQ from 09:35 to the close when its first five minutes closed up, with a stop at the five-minute low | intraday_momentum | REJECTED | league 1 round 1: failed made money at double cost, beat its coin-flip twins |
| L06 | Each morning, take the equity fund with the most unusual opening volume and own it on an up first five minutes | intraday_momentum | REJECTED | league 1 round 1: failed made money at double cost, beat its coin-flip twins |
| L07 | Buy SPY one minute after a large down opening and hold until the gap is filled or the close | liquidity_provision | REJECTED | league 1 round 1: failed beat its coin-flip twins |
| L08 | Buy SPY one minute after a large up opening and hold to the close unless the gap is fully given back | intraday_momentum | REJECTED | league 1 round 2: failed beat its coin-flip twins |
| L09 | Buy a sector fund for 30 minutes after a sharp 30-minute fall that SPY did not share | liquidity_provision | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L10 | At 15:30 buy the sector fund that has fallen most since yesterday's close and sell at the close | liquidity_provision | REJECTED | league 1 round 1: failed made money after costs, made money at double cost |
| L11 | Own SPY in the last half hour after a large rise from yesterday's close to 15:30 | options_hedging | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L12 | Own SPY in the last half hour after a large fall from yesterday's close to 15:30 | liquidity_provision | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L13 | In each half hour, own the sector fund that has done best in that same half hour over the last 20 sessions | intraday_periodicity | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L14 | When SPY and DIA drift apart over 30 minutes, buy the one that lagged and hold it 30 minutes | liquidity_provision | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L15 | On CPI, payrolls and FOMC days, buy SPY for an hour after the first reaction to the release is a sharp fall | liquidity_provision | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| L16 | Own SPY in the last half hour after an up first half hour, only on unusually volatile mornings | options_hedging | REJECTED | league 1 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| O01 | Sell a one-week at-the-money SPY put at 15:45 on the last session of each week, fully cash-secured, and buy it back at 15:45 on its expiry day | volatility_risk_premium | FORWARD_TEST | running in the options bot in shadow from 2026-12-07, UNPROVEN; judged only forward against its delta-matched control (no backtest exists); merged 2026-12-05 00:53 Pacific |
| O02 | Each session at 15:45, sell an at-the-money SPY put that expires at the next session, fully cash-secured, and buy it back at 15:45 on that session | volatility_risk_premium | FORWARD_TEST | running in the options bot in shadow from 2026-12-07, UNPROVEN; judged only forward against its delta-matched control (no backtest exists); merged 2026-12-05 00:53 Pacific |
| O03 | Sell a one-week at-the-money SPY put spread (the put 5% below bought as a wing) at 15:45 on the last session of each week, fully cash-secured as O01, and close both legs at 15:45 on their expiry day | volatility_risk_premium | CARD | card registered (committed before any data); forward-only, waits for options-bot code built in a session the owner watches |
| R001 | D09 with one change. Each session leave out the stocks that filed an SEC 8-K with item 2.02 (results), 4.02 (earlier accounts no longer to be relied on) or 5.02 (a director or officer leaving or joining) during the five formation sessions | liquidity_provision | REJECTED | bank bar on ranks 201-400: beat its twins with p at most 0.05, t of at least 3 |
| S07 | Own SPY for an hour after it crosses up through a multiple of $5 | intraday_momentum | REJECTED | league 2 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |
| S09 | Buy SPY at its first touch of yesterday's low from above; sell after an hour, at a break below the level, or at the close | liquidity_provision | REJECTED | league 2 round 1: failed made money after costs, made money at double cost, beat its coin-flip twins |

Trials recorded so far: 251 (every backtest run counts).
Lockbox looks used: 8.
