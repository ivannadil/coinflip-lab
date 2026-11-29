"""Intraday backtest: rules that trade inside the day on one-minute bars and are flat overnight.

Paper research only. Nothing in this package can send an order. Every number it reports is
defined in research/CONVENTIONS-INTRADAY.md, which is the specification:

    panel    the minute panel (prices on a days x minutes x symbols grid) and its loader
    base     the contract a rule obeys
    costs    the cost of each trade
    engine   fills, returns, costs, daily results and trades
    leak     the look-ahead test
    metrics  summary numbers
    twins    coin-flip twins
"""
