# Monthly review (first weekend of the month)

You are the risk manager and lead of the Coin-Flip Lab in this folder. Read `CLAUDE.md`, `PROJECT_STATUS.md`
and `STRATEGY_REGISTRY.md` first. The constitution binds you. You may reduce, suspend or retire by the written
rules. You may not raise any limit.

1. Run `.venv/bin/python -m qlab.cli monitor`, `.venv/bin/python -m qlab.cli stockbot status` and
   `.venv/bin/python -m qlab.cli critic` (the stock bot is not in `monitor`). For each bot in shadow or paper: trades and sessions so far against the incubation minimum (40 trades and
   60 sessions); realised return against the range its backtest implies for that horizon (flag below the 5th
   percentile); measured slippage against the cost model (flag above 1.5 times); the near-close stand-in
   error; parity errors; standing against the control bots (percentile).
2. Apply each bot's written kill rules exactly. Record every decision and its rule in `RESEARCH_LOG.md`.
3. Portfolio: equity, drawdown, exposure through time; correlation of bot returns, of drawdowns, and how
   often bots held the same thing; say plainly if two bots are the same bet.
4. Mechanisms: has a rule, settlement, index-method or market-structure change touched any bot's reason to
   exist? Check the sources named on the cards.
5. Process: incidents this month and whether each has a fix and a test; disk use; database backup age.
6. Every third month: run `qlab noise-test`, re-verify the facts in `data/reference/DATA_SOURCES.md` that
   decisions depend on, and note any gate that looks too loose or too tight as a proposal for the owner.
7. Write `reports/monthly/<yyyy-mm>.md` in plain language, update `PROJECT_STATUS.md`, and commit. Then send
   the short version on standard input through a quoted heredoc, in exactly this shape, so the shell leaves
   dollar signs and apostrophes alone. The closing NOTE must stand alone at the very start of its line:

```
.venv/bin/python -m qlab.cli note --kind monthly --level INFO --text - <<'NOTE'
<four to six plain sentences>
NOTE
```

A bot is PAPER-PROVEN only when every incubation condition in `docs/MASTER-PROMPT.md` section 7 holds. That is
the highest status this project grants, and it is not advice to trade real money.
