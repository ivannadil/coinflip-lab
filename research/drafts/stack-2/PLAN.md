# Stack 2 in plain words (2026-12-12)

Paper research only. Written before any data run. The full rules are in the card,
`research/hypotheses/H043-long-short-stock-stack.md`. Nothing here touches D09, the options bot, the fund bots or any
schedule.

## What the stack holds

- **Stocks only.** It picks from each month's 200 most-traded S&P 500 stocks, the lab's top 200. Funds are read as
  signals but never bought.
- **Nine small books, called sleeves.** Each month, and once a week for one of them, a sleeve ranks the stocks.
  - It buys the top fifth, about 35 to 40 stocks, and sells the bottom fifth short.
  - The two sides are sized so that the market's rises and falls cancel (beta-neutral). A sleeve makes money only if
    its buys beat its shorts.
- **Each sleeve gets a ninth of the money.** When two sleeves hold the same stock on opposite sides, the positions
  cancel before any trade.
- **The nine signals:**
  1. **Smooth winners:** stocks that rose over the past year in many small steps, against those that fell the same
     way.
  2. **Last month's losers against their sector fund,** which tend to bounce back.
  3. **The same bounce,** after taking out what the market and the sector explain.
  4. **Calm stocks** against jumpy ones.
  5. **Stocks with a sudden jump in trading volume last week,** because the attention tends to lift them.
  6. **Dividend payers** in the month they usually pay, against payers in their other months.
  7. **New idea:** stocks that tend to move with bonds, credit, gold, oil or the dollar, after those markets moved
     last month, on the bet that the stocks catch up.
  8. **New idea, weekly:** when a sector fund trades unusually heavily, bet that its stocks give back the push.
     Often this sleeve sits in cash.
  9. **New idea:** stocks that climbed fast in the trading-volume ranking over three months are sold short, and
     stocks that fell in it are bought.
- **Left out by the written rule, before any result:**
  - the daytime-only signal, because its published edge is earned only between the open and the close, while this
    stack trades only at the open and holds day and night;
  - the two signals that read SEC filings, on your "Yes, drop them", so the live bot needs no new daily download.

## How shorting is costed

- **Trading.** Every buy and every short sale is placed at the market's opening auction. It pays the lab's usual
  charge, your choice of 2026-11-29: each stock's measured spread, as for a closing-auction trade, plus a small fee.
  For these stocks that is about 1 bp (0.01%) of the amount traded, each way.
- **Borrowing.** 1% a year on the value sold short, charged for every calendar day. Large stocks usually cost much
  less to borrow. The lab has no borrowing data, so this is set high on purpose.
- **No interest on short-sale cash,** as in an ordinary brokerage account. Cash that the buying side does not use
  earns the T-bill rate.
- **Dividends.** A short pays the dividends of the stock it borrowed.
- **The SEC's short-sale rule (Rule 201).** After a stock falls 10% within a day, no new short is opened in it at the
  next open.
- **Assumed:** any of the 200 stocks can always be borrowed. That is the main simplification.
- **The stress test** doubles the trading costs and the borrowing fee.

## What the test asks

- **One question:** do these signals pick better stocks than chance?
  - Each of 200 coin-flip twins holds random stocks from the same list in exactly the same pattern: the same days,
    the same number of stocks, each held for the same number of months, sized the same way.
  - The stack must beat at least 95% of them.
  - It must also make money after all costs, survive doubled costs, hold up in both halves (2017-2019 and 2020-2021)
    and agree with four nearby settings.
- **Years judged:** February 2017 to December 2021, about five years. 2022 onward, and the next 200 stocks (ranks
  201 to 400), stay sealed.
- **Before the one counted run, a check of the machinery.** 200 stacks of random stocks, built in the same pattern,
  must pass at most 5% of the time.
- **If it fails:** written up, and Stack 2 stops. No second try.
- **If it passes:** an independent audit; then the sealed years and the next 200 stocks, each only on your yes; then
  a red-team review.

## The shadow bot

Whatever the result, the card's frozen rules will run live on paper:
- a pretend $10,000 book beside a coin-flip control book;
- decisions after the close, fills at the next open;
- labelled UNPROVEN unless the card passes;
- never changed because of live results;
- no real orders.

## What to expect, honestly

- **The likeliest result is a fail.**
  - Published stock signals keep about half their strength after publication, and less in the biggest stocks.
  - Five years is short: the stack must beat chance by roughly 2 to 4 points a year to show it.
  - Costs and shorting charges come to roughly 0.7 to 1.2% a year, most of it the cost of shorting.
- **My guess:** about one chance in ten that it passes every check.
- **A pass** would be the lab's first stock-picking edge shown against random stocks with the market taken out.

## When

- **The order:** build, blind tests, an independent review, the machinery check, then the one counted run.
- **The machinery check is the slow step.** It is about 40,000 simulated stacks. The build has to make each one
  fast; the lead will give a date once the engine exists.
- **Nothing needs you on Monday between 12:40 and 1:55 pm.**
