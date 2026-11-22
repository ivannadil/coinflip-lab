# Coin-Flip Lab

A research lab and paper-trading system for a small portfolio of trading bots. The standard is literal:
a bot has to beat coin-flip twins that trade as often, hold as long and pay the same costs. Everything is
**paper trading**. The code refuses to run in any other mode.

## Where it stands (November 2026)

The first batch tested twelve hypotheses and rejected ten, most of them at the gates before the lockbox. Two are
in shadow (decisions logged, no orders) next to coin-flip control bots: H004, leaning against month-end
rebalancing by balanced funds (SPY against IEF), and H007, owning long Treasuries (TLT) for the last three
sessions of the month. An independent red-team review rated both "weakened". Every backtest run is counted
(54 trials so far), so the deflation for multiple testing uses the real number of tries, and the 2022-onward
lockbox has been opened three times, once for each idea that reached it. The full table is in
`STRATEGY_REGISTRY.md`; why each idea failed is in `research/reports/`.

## How it was built

I set the goal and the ground rules: beat a coin flip honestly, paper money only, commit every hypothesis
before testing it, and look at the lockbox once. Claude Code agents wrote the code and do the research under
those rules, which are spelled out in `CLAUDE.md` and `docs/MASTER-PROMPT.md`. A five-minute job runs the paper
book on trading days, and scheduled check-ins review it. 126 tests cover the engine, the statistics and the
safety switches.

## Where to look

- **Where things stand:** `PROJECT_STATUS.md`
- **What has been tested and what happened:** `STRATEGY_REGISTRY.md`, `RESEARCH_LOG.md`, `research/reports/`
- **How to run, stop and fix it:** `OPERATIONS.md`
- **The rules every session follows:** `CLAUDE.md`; the full brief is `docs/MASTER-PROMPT.md`
- **How numbers are computed:** `research/CONVENTIONS.md`

## Quick start

    cd ~/coinflip-lab
    .venv/bin/python -m pytest                      # all tests
    .venv/bin/python -m qlab.cli research status    # every hypothesis and its status
    .venv/bin/python -m qlab.cli status             # the paper book, bots, switches
    .venv/bin/python -m qlab.cli replay --date 2026-11-19 --fresh   # dry-run a past session in a sandbox

To work on it with Claude Code, open a session in this folder: `CLAUDE.md` loads by itself.

## How an idea becomes a bot

1. A mechanism (who is forced or paid to do what) and the literature on it.
2. A hypothesis card with exact rules, committed to git before any test.
3. Pre-lockbox gates on data to 2021: no look-ahead, enough trades, positive after costs, beats its coin-flip
   twins, survives doubled costs, stable through time, holds after the source paper, neighbours agree, more
   than market exposure, deflated for the number of trials, and false-discovery control across the batch.
4. An independent clean-room replication.
5. One look at the lockbox (2022 onward). Never a second.
6. A red-team memo.
7. Shadow (decisions logged, no orders), then paper incubation next to coin-flip control bots.

Most ideas stop at step 3. That is the system working.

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

Not financial advice. A backtest, a lockbox pass and a paper record are evidence, not a promise.
