"""Stock backtest for league 4: rules that pick among the monthly top 200 S&P 500 stocks on 30- (or 15-) minute
bars, holding overnight and for days.

Paper research only. Nothing in this package can send an order. Every number it reports is defined in
research/CONVENTIONS-STOCKS.md, which is the specification; the choices made where the page is silent or could not
be followed as written are in research/drafts/league-4/ENGINE-NOTES.md.

    actions  splits, dividends and spin-offs, derived from the daily files
    panel    the stock panel (days x bars x keys), its rules view and its builder with the bar cache
    base     the contract a rule obeys
    costs    the cost of each trade
    engine   fills, returns, costs, daily results and trades
    leak     the look-ahead test
    metrics  summary numbers
    twins    coin-flip twins (the stock swap, matched on volatility)
"""
