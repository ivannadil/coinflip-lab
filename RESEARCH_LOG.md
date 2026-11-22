# Research log

Dated decisions and findings, newest at the bottom. Numbers always carry their evidence tier
(T2 = our backtest before the lockbox, T3 = after the source paper's sample, T4 = the one lockbox look,
T5 = after the model's knowledge cutoff or live paper trading).

## 2026-11-21: lab set up, first batch registered

- **Evidence slices fixed before any research** (in `qlab/config.py`): development to 2015-12-31, validation
  2016-01-01 to 2021-12-31, lockbox from 2022-01-01. The model that wrote these hypotheses has training data
  to about 2026-06-30, so results after that date are reported on their own line.
- **Data:** daily bars for 21 ETFs from Yahoo (yfinance), VIX from Cboe, T-bill yield from Yahoo `^IRX`.
  All 21 ETF series passed the quality checks (one zero-volume bar in XLI). Stooq no longer serves CSV to
  scripts and FRED's CSV endpoint failed from this machine today, so there is **no second source**
  cross-checking prices yet. That is a known limitation of every number below.
- **FOMC dates** were built from federalreserve.gov pages (286 rows, 271 scheduled). Only scheduled meetings
  are used. Notes on judgement calls are in `data/reference/fomc_dates.README.md`.
- **Disclosure: five smoke runs came before registration.** While checking that the engine ran, I ran five
  rules once each on pre-lockbox data and saw the results before the cards existed: overnight SPY, turn of
  month SPY, dip-buy SPY, the rebalancing-flow rule, and FOMC day SPY. Their cards (H001, H003, H004, H005,
  H008) use exactly the parameters of those runs, and each run is counted as a trial (`prior_trials: 1`).
  The other seven testable cards were written before any run.
- **Costs assumed:** 1.5 basis points per side on every auction trade (0.5 spread + 1.0 slippage), although
  auction orders pay no spread. Idle cash earns the T-bill rate and all results are in excess of it.
- **Batch 1:** 16 cards. 12 testable now with daily bars; H013 to H015 wait for data; H016 (Halloween) is
  not tested because one decision a year cannot be told apart from luck.
