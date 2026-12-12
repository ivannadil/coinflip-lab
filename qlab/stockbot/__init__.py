"""The stock bot: league 4's daily bot, shadow or paper (docs/STOCK-BOT.md). PAPER ONLY.

It runs, every trading day, the league-4 rules listed in config/stockbot.yaml with the exact rule classes of
qlab/stocks/rules.py on the exact panel of qlab/stocks/panel.py, books would-be fills at the official open and close,
and posts every decision and fill to Discord. In stage paper (recorded in the ledger, set only on the owner's yes:
qlab/stockbot/stage.py) its closing trades also become orders in the lab's own paper simulator, var/stockbot/paper.db
(qlab/stockbot/paper.py), which never leave the machine.

Its network calls: Alpaca's market-data host (qlab.data.minute._get, which refuses any other path) and the lab's
Discord notifier; and, only in stage paper with the switch alpaca_paper_mirror.enabled on, qlab/stockbot/mirror.py,
which reaches Alpaca's paper trading host (https://paper-api.alpaca.markets) through the unchanged guards of
qlab.execution.alpaca_paper.AlpacaPaper. Nothing else in this package can place an order or reach a trading endpoint.
"""
