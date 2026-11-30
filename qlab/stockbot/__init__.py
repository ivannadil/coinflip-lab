"""The stock bot: league 4's daily shadow bot (docs/STOCK-BOT.md). PAPER ONLY.

It runs, every trading day, the league-4 rules listed in config/stockbot.yaml with the exact rule classes of
qlab/stocks/rules.py on the exact panel of qlab/stocks/panel.py, books would-be fills at the official open and close,
and posts every decision and fill to Discord. Nothing in this package can place an order or reach a trading
endpoint: its only network calls are Alpaca's market-data host (qlab.data.minute._get, which refuses any other path)
and the lab's Discord notifier.
"""
