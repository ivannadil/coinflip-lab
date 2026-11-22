# Project status

Last updated: 2026-11-21 (first build and first research batch). Everything is paper trading.

## Where things stand in one paragraph

The lab is built and tested. Twelve hypotheses were run through the full pipeline: ten are rejected, two
(H004 month-end rebalancing flow, H007 month-end Treasuries) passed their gates, an independent audit, their
single lockbox look and a red-team review, and are listed in **shadow** with a coin-flip control bot each.
Neither is proven; the red team rated both "weakened" and H007 starts on watch. **Nothing is scheduled or
running.** The tick, the scheduled Claude sessions, Discord and the broker paper account are staged and wait
for the owner.

## What exists and how it was checked

| Part | State | Checked by |
|---|---|---|
| Data layer (Yahoo daily bars for 21 ETFs, Cboe VIX, T-bill yield; cache with provenance; quality checks) | working | `qlab data refresh`: all series usable; raw closes agree with nasdaq.com within 0.1% on 99.96%+ of days (SPY, IEF, TLT, last ten years) |
| Exchange calendar helpers (holidays, early closes, month positions, option expiry) | working | tests |
| Backtest engine (night/day segments, auction fills, costs, cash accrual) | working | hand-computed portfolio to the cent; dividend and weekend-interest tests; independent clean-room replication of five strategies |
| Look-ahead scramble test | working | planted look-ahead is caught; all strategies pass |
| Statistics (Newey-West t, coin-flip twins, bootstrap, PSR and DSR, PBO, Holm and BH, alpha regression) | working | each against a known answer |
| Research pipeline (cards, ledger, gates, lockbox-once, reports, promotion) | working | integration test; 54 trials and 3 lockbox looks recorded |
| Gate calibration | passing | 1 of 200 no-edge strategies passed G1 to G5 and G8 (0.5%; limit 5%) |
| Paper simulator, risk manager, tick, reports, dashboard, Discord sender | working | 96 tests; 10-session replay with the real bot list, 40 of 40 phases, all decisions matched on final data |
| Alpaca paper adapter | built, disabled | offline guard tests only (refuses non-paper URL and non-PK keys); never connected |
| Monitor (each bot since promotion against its history and its twins) | working | run on the post-cutoff slice |
| Scheduled-session prompts and headless wrapper | written, not installed | wrapper syntax check only; no scheduled session has run |
| launchd tick job | template and install script written, **not installed** | `ops/install.sh` without `--yes` prints the plan and changes nothing |

Tests: 118 passing (`.venv/bin/python -m pytest`).

## Research

See `STRATEGY_REGISTRY.md` (generated) and `RESEARCH_LOG.md`.

- Rejected before the lockbox: H001, H002, H003, H006, H008, H009, H010, H011, H012.
- Passed everything to 2021, then failed its lockbox look: H005 (FOMC day).
- In shadow: H004 (20% of virtual capital), H007 (10%), each with a coin-flip control bot.
- Parked: H013 (data now exists, see Next), H014 and H015 (need minute bars), H016 (too few observations).

Lockbox figures (T4, 2022-01-03 to 2026-11-20, one look each): H004 +4.9% a year, Sharpe 0.75, t 1.9, beat
86% of twins. H007 +1.0% a year, Sharpe 0.19, t 0.4, beat 90% of twins. H005 -0.2% a year.

**Watch items**
- H007 is below the 5th percentile of its own history over the 101 sessions since 2026-06-30 (-5.2%, four
  trades). It may not move from shadow to paper until a written review clears this.
- H004 and H007 share a leg: on H004's bond days their daily correlation is 0.92. Treat them as about
  one and a half bets, not two.
- Both survivors depend on a handful of sessions each month (H004: the fourth-to-last; H007: the last).

## Needs you

1. **A yes or no on switching on the schedule.** Installs the 5-minute tick (launchd) and the scheduled
   Claude sessions. `ops/install.sh` shows exactly what the tick install does.
2. **Discord webhook:** create it, then `ops/set-secret.sh DISCORD_WEBHOOK_URL` in a terminal.
3. **Optional Alpaca paper account and keys** (`ops/set-secret.sh ALPACA_PAPER_KEY_ID`, then
   `ALPACA_PAPER_SECRET_KEY`), then `execution.alpaca_paper.enabled: true` in `config/system.yaml`.
4. **Sleeping laptop:** choose between keeping the Mac awake on market mornings and a scheduled wake
   (`OPERATIONS.md`).
5. **A decision on the proposed gate change** (validation mean at least 30% of development mean), described
   at the end of the 2026-11-21 research log entry.

## Next (for the next working session)

1. If the schedule is approved: install it, confirm the first tick, and watch the first month-end window.
   H004's November window is the last five sessions: 11-23, 11-24, 11-25, 11-27 (early close) and 11-30.
   Its first decision was due at the close of 11-20, before the system existed, so the shadow log will start
   inside the window. H007 holds 11-25, 11-27 and 11-30, entering at the close of 11-24. The market is closed
   on 11-26.
2. Weekly research sprint (at most six new cards):
   - H013 macro-announcement days: the release calendar now exists
     (`data/reference/macro_release_dates.csv`). Write the runnable card, commit, run.
   - The fourth-to-last-session lead and the split of H004 into its stock and bond sides, each as its own
     card with a t hurdle of 3 because they were noticed in data.
   - A slow trend-following reference sleeve, as a benchmark and not as an original edge.
3. Review H007's watch flag in writing after the November month-end.
4. When Alpaca paper keys exist: connect the free IEX minute data, measure how much history it really gives,
   and re-open H014 and H015.

## Known limitations

- Yahoo data is unofficial. Its dividend adjustment has no second source. SPY's opening prices differ from
  nasdaq.com's on 0.6% of days (both survivors trade only at closes).
- Costs are a model (1.5 bps a side). No real fill has been observed yet.
- Near-close strategies (H004) decide on a price a few minutes before the close. On 2026-11-20 Yahoo's last
  one-minute price was 16 bps from the official close. The daily parity check records this gap.
- The simulator allows fractional shares; a real $10,000 account trading whole shares in the auctions could
  not match it exactly.
- No tick has run on a live trading day yet, and no scheduled Claude session has run at all.
- The first hypotheses were proposed by a model that has read about markets up to mid-2026. Only data after
  that, and the forward record, are fully clean.
- `claude --help` on this machine (2.1.287) does not list `--max-turns`; the wrapper relies on
  `--max-budget-usd` and a wall-clock limit instead.
