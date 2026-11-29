# Plan: watch every stock, act when one breaks its rules (league 4)

Written 2026-11-29. **A plan, not built.** Paper trading only.

## What the owner asked for

> At the end if NOTHING still works then maybe we come up with certain rules that if any stocks go out of, we do
> certain stuff like buy or sell that gives us a profit, and during trading days we monitor ALL of the stocks and
> if one of them go out of our rules, then we get profit, doesnt need to be 100% of the time but a LOT, profit.

So far the lab has tested rules on 21 funds. This plan moves the contest to individual stocks: each rule watches
every stock in a list all day and acts on any stock that leaves its normal range.

## What the reading already says (notes of 2026-11-28 and 2026-11-29)

- **The one consistent finding:** a sharp move with no news behind it tends to partly reverse; a move on news
  tends to continue. Bars cannot see news, so rules use stand-ins: the market and the stock's sector did not move,
  and it is not an earnings day.
- **The sizes are small.** Published intraday edges in single stocks are about the size of one round trip's cost.
  The best-known half-hour pattern (Heston, Korajczyk and Sadka) loses money after spreads by its own authors'
  table. The end-of-day reversal in stocks is weakened since 2019. "Stocks in play" breakouts lost money after
  realistic fills since publication.
- **Costs in large stocks are often one cent**: about 0.5 basis points a side on a $200 stock and 2 on a $50 stock,
  plus slippage. Cheap, but a rule that trades hundreds of times pays it hundreds of times.
- **"Profit a lot of the time" is not the test.** The lab's Bollinger rule won 76% of its trades and failed. A
  rule is judged on what it makes after costs per trade and against its coin-flip twins.

## What the lab would need

1. **A stock list without hindsight.** Which stocks were in the S&P 500 on each past date. A free list since 1996
   exists on GitHub (MIT licence, partly from Wikipedia, with known gaps). Using today's members instead would
   inflate past returns by up to 8% a year. **A download: needs the owner's yes.**
2. **Minute prices for every stock on that list since 2016**, including the ones that later left it. Through the
   same Alpaca keys (data only). About 700 symbols, roughly 15 to 18 GB at the current compression (37 GB is free),
   and about six hours of downloading, so an overnight job. Alpaca has gaps for some delisted and renamed
   companies; the run would report every gap. **A download: needs the owner's yes.** A smaller start: the 200 most
   traded stocks on each date, about a third of the size.
3. **Measured costs for stocks**, sampled from past quotes the same way as for the funds.
4. **An engine that works one day at a time.** The fund engine holds everything in memory; 500 stocks for ten
   years would need about 26 GB. Same rules, same tests (look-ahead, twins, double costs), new memory layout.
5. **A decision on selling short.** "Buy or sell" can mean betting on a fall. The lab has been long-only from the
   start. Short selling in a simulation needs borrow fees and hard-to-borrow rules. **The owner's call.**

## A first slate, to be written properly only if the plan goes ahead

Each rule would be written down before any stock price is read, with twins and neighbours, as in leagues 1 to 3:

- **A sharp fall the market did not share**: a stock down more than k of its own typical 30-minute moves while
  SPY and its sector fund are flat; buy, hold 30 to 60 minutes. (The fund version, L09, lost; stocks are where the
  published effect is.)
- **Out of its own band**: a stock k standard deviations below its own intraday VWAP, on a day with no earnings
  news; buy, sell at VWAP or the close. (The owner's band idea, on stocks.)
- **The day's biggest losers at 15:30**, among large stocks: buy and sell at the close (the end-of-day reversal).
- **Opening gaps in single stocks** with no earnings that morning.

The contest machinery (luck test across the field, two rounds, a held-back final, an audit) stays the same.

## What to expect

From the reading, most of these will not survive costs. The value of running them properly is that the answer
would be the lab's own, on stocks rather than funds. Nothing above is advice to trade.
