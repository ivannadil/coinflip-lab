# Coin-Flip Lab

A research lab and paper-trading system for a small portfolio of trading bots. Each bot has to beat its coin-flip twins: bots that trade as often, hold as long and pay the same costs, but choose at random. It's all paper trading, and the code refuses to run in any other mode.

## Where it stands (December 2026)

So far 67 of 75 ideas have been rejected, all but five of them before they got near the lockbox (the held-out data from 2022 on). Two got through and are in shadow, which means they log decisions but place no orders, each next to a coin-flip control bot:

- H004 leans against the month-end rebalancing that balanced funds do (SPY against IEF).
- H007 owns long Treasuries (TLT) for the last three sessions of the month.

A separate red-team agent, whose whole job is to show a result is false, rated both "weakened". The last six haven't been decided. Two sell SPY puts and have no backtest, so only their live days count. Three are short of data, and one is waiting for its code.

Two of the rejected ideas still run, marked unproven, so I can see how they do live. D09 buys the two large stocks that fell most against their sector during trading hours over the past week, and it trades on paper. H043 is a long-short stock portfolio in shadow.

Every new backtest gets counted (251 so far), so the correction for multiple testing uses the real number of tries for that kind of idea. The lockbox has been opened eight times: once each for seven ideas, and once more to run D09 on a different set of stocks (the next 200 by trading volume), where it failed again. The full table is in `STRATEGY_REGISTRY.md`, and why each idea failed is in `research/reports/`.

## How it was built

I set the goal and the ground rules: beat a coin flip honestly, paper money only, commit every hypothesis before testing it, and look at the lockbox once per idea. Claude Code agents wrote the code and do the research under those rules, which are written out in `CLAUDE.md` and `docs/MASTER-PROMPT.md`. A job that runs every two minutes handles the paper book on trading days, and scheduled check-ins review it. About 5,000 tests cover the engine, the statistics and the safety switches.

## Where to look

- `PROJECT_STATUS.md` for where things stand
- `STRATEGY_REGISTRY.md`, `RESEARCH_LOG.md` and `research/reports/` for what's been tested and how it went
- `OPERATIONS.md` for how to run it, stop it and fix it
- `CLAUDE.md` for the rules every session follows (the full brief is `docs/MASTER-PROMPT.md`)
- `research/CONVENTIONS.md` for how the numbers are computed

## Quick start

    cd ~/coinflip-lab
    .venv/bin/python -m pytest                      # all tests
    .venv/bin/python -m qlab.cli research status    # every hypothesis and its status
    .venv/bin/python -m qlab.cli status             # the paper book, bots, switches
    .venv/bin/python -m qlab.cli replay --date 2026-11-19 --fresh   # dry-run a past session in a sandbox

To work on it with Claude Code, open a session in this folder and `CLAUDE.md` loads by itself.

## How an idea becomes a bot

1. A mechanism (who is forced or paid to do what) and the literature on it.
2. A hypothesis card with exact rules, committed to git before any test.
3. Gates on data through 2021: no look-ahead, enough trades, positive after costs, beats its coin-flip twins, survives doubled costs, stable through time, still holds after the source paper came out, neighboring settings agree, more than just market exposure, deflated for the number of trials, and false-discovery control across the batch.
4. A clean-room replication by a separate agent that rebuilds the result from the card and the raw data without seeing the original code or numbers.
5. One look at the lockbox (2022 onward), never a second.
6. A red-team memo.
7. Shadow (decisions logged, no orders), then paper incubation next to coin-flip control bots.

Most ideas stop at step 3.

## Layout

    qlab/        code: cal, data, backtest, research, strategies, portfolio, execution, live, notify, reports
    research/    hypothesis cards, reports, audits, literature notes, conventions
    config/      system settings, risk limits, the active bot list (changed only by `qlab promote`)
    prompts/     the scheduled Claude sessions (morning check, evening review, weekly research, monthly review)
    ops/         launchd template, install / uninstall, secret-setting script, headless Claude wrapper
    data/        cached downloads (not in git) and reference data with provenance
    var/         ledger, paper book, logs (not in git)
    reports/     daily, weekly, monthly, ops notes, dashboard
    tests/

Not financial advice. An idea can pass the backtest, the lockbox and paper trading and still lose money.
