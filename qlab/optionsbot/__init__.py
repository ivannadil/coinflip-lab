"""The options bot: cards O01 and O02 in shadow (docs/OPTIONS-BOT.md, research/drafts/options-1/SPEC.md). PAPER ONLY.

It runs two cards (a weekly and a one-session cash-secured SPY put) and their declared neighbours as books of pretend
money, each beside a control that holds the same market exposure in SPY shares and T-bills. It records decisions and
would-be fills; it can never place an order. Its only network calls are Alpaca's market-data host (through
qlab.data.minute._get, which refuses every trading path and every other host) and the lab's Discord notifier. Its own
ledger is var/optionsbot/state.db: nothing here reads or writes the fund bots' or the stock bot's books.
"""
