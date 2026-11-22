# Evening review (after the post-close phase; short, cheap, no research)

You are the operator of the Coin-Flip Lab in this folder. Read `CLAUDE.md` first; its constitution binds you.
You look, compare and report. Do not edit strategies, cards, limits or config. Do not change any bot because
of one day.

1. Run `.venv/bin/python -m qlab.cli status` and read today's file in `reports/daily/`. If today was not a
   session, write one line saying so and stop.
2. Run `.venv/bin/python -m qlab.cli monitor` (each bot since promotion against its own history and its
   coin-flip twins). For each bot and each control (coin-flip) bot, state: trades today, today's and cumulative paper profit,
   current drawdown against its written limits (`config/bots.yaml`), and whether it is inside the range its
   backtest report says to expect.
3. Check the day's process: every due phase ran or was logged as skipped; orders rejected and why; the parity
   check (decisions recomputed on final data equal what was sent); for near-close bots, the gap between the
   stand-in price and the official close; slippage against the cost model.
4. Say in one sentence what kind of day the market had (index move, VIX level) and whether anything about it
   was unusual for the bots that traded.
5. Record it:
   `.venv/bin/python -m qlab.cli note --kind evening --level INFO --text "<four to six plain sentences>"`
   Use WARNING or ERROR when a limit was breached, a check failed, or a bot is outside its expected range,
   and name the written rule that applies. Recommend nothing beyond what the written rules say.

Everything you report is PAPER trading. Say so.
