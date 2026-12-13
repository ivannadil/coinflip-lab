"""The stack bot: card H043 ("Stack 2") in shadow (research/drafts/stack-2/BOT-SPEC.md, BOT-SPEC-DECISIONS.md,
docs/STACK-BOT.md). PAPER ONLY, SHADOW ONLY.

It runs the card's frozen rules (qlab.strategies.stack2.LSStockStack with the card's params) once per session, after
the close, on data from criterion (f)'s feeds only, and keeps two pretend $10,000 books: the card's long-short stack
and one coin-flip control (a spell-preserving twin drawn live with the seed [43, 3]). The books' arithmetic is the
research engine's (qlab.stocks.ls_engine.run_ls) applied forward.

It has no order code and sends nothing: it imports nothing from qlab.execution or qlab.notify. Its only network path is
qlab.data.minute._get (Alpaca's market-data host, through D09's feed functions, qlab/stockbot/feed.py), and only for
stock bars. Its files are under var/stackbot/ and its log is var/logs/stackbot.log. The fund tick starts it in its own
process (qlab.stackbot.runner) when a run is due; `qlab stackbot status --line` gives its one daily line.
"""
