# Slate 2: draft rules around scheduled news, price levels and other predictable flows (PAPER, not registered)

Drafted 2026-11-29 by the mechanism analyst, from `BRIEF.md` in this folder. These are **drafts**, not hypothesis
cards: nothing here is registered, coded or run. All money is pretend money.

**What was and was not read.** Read: the brief; every note in `research/papers/`; `STRATEGY_REGISTRY.md`; every card in
`research/hypotheses/` and its errata; every draft in `research/drafts/league-1/` with its README and approval; both
conventions files; `PROJECT_STATUS.md`, `docs/INTRADAY-LEAGUE.md` and sections 3 to 8 of `docs/MASTER-PROMPT.md`; the
reference READMEs; and a few rows of the two calendar files and parts of the engine's code (`qlab/cal.py`,
`qlab/data/panel.py`, `qlab/intraday/panel.py`, `qlab/research/runner.py`, `qlab/strategies/base.py`), to check field
names, calendar helpers and the twin contract. Not opened: anything in `research/reports/` or `research/audits/`, and no
price file.

Results seen anyway, because they sit in files the brief points to: the registry's list of failed gates,
`PROJECT_STATUS.md`'s batch-2 table and lockbox lines (for example H013: +1.49% a year, rejected; H005: -0.2% a year in
its lockbox), and the headline means in the H013 and H022 errata. No segment-level, neighbour-level or per-window result
of any card was seen. No setting below was chosen from a result; each one's reason is on its draft.

## The slate, ranked by the strength of the mechanism

Trades and costs are estimates or calendar counts (no prices were read). Daily costs are at the lab's 1.5 bp a side;
intraday costs at the measured SPY cost of about 1 to 1.3 bp a round trip.

| Rank | Id | Rule in one line | Engine | Family | Notes' verdict | Trades a year | Cost a year | Twin | t |
|---|---|---|---|---|---|---|---|---|---|
| 1 | S01 | SPY from the close before monthly option expiration to the expiration-day open | daily | options_hedging | ALIVE per the authors' own sample; UNVERIFIED; no independent test | 12 | 0.36% | custom: other nights of the same weekday | 3.0 |
| 2 | S02 | SPY in the even weeks of the FOMC cycle | daily | event_risk_premium | CONTESTED (no test after 2016; re-attributed to yields) | ~26-32 | ~0.8-1.0% | shift | 2.0 |
| 3 | S03 | TLT for 15 sessions after an FOMC day on which TLT rose | daily | post_announcement_drift | ALIVE in-sample (not re-tested; needs a surprise measure, here a stand-in) | ~4 | ~0.12% | custom: random FOMC days, same year | 3.0 |
| 4 | S04 | **Owner's "day of":** SPY in the session before a CPI or payrolls release and through the night of the number, out at the next open | daily | event_risk_premium | CONTESTED (overnight pre-release drift; "sell the news") | ~24 | ~0.72% | custom: same pattern, ordinary dates | 3.0 |
| 5 | S05 | The three sector funds nearest their 52-week highs, each month's pick held six months | daily | trend_following | CONTESTED at industry level (WEAKENED for stocks, DEAD for the market) | ~5-15 entries | under 0.06% | custom: random sector picks | 3.0 |
| 6 | S06 | **FOMC version:** TLT in the session before an FOMC announcement, out at that close | daily | event_risk_premium | CONTESTED (one unpublished paper for, two peer-reviewed against) | 8 | 0.24% | custom: ordinary sessions, month-end matched | 3.0 |
| 7 | S07 | SPY for an hour after it crosses up through a multiple of $5 | intraday | intraday_momentum | Order clustering ALIVE; stop-loss acceleration CONTESTED for US ETFs | ~75-125 | ~0.8-1.6% | custom: the same rule on a non-round grid | 3.0 |
| 8 | S08 | **Owner's "day before":** SPY in the session before a CPI or payrolls release, out at that close | daily | event_risk_premium | CONTESTED, with a published null for this window (Lucca-Moench) | ~24 | ~0.72% | custom: same pattern, ordinary dates | 3.0 |
| 9 | S09 | SPY at its first touch of yesterday's low from above, out after an hour or at a break | intraday | liquidity_provision | No return evidence found (bounce statistics ALIVE, not tradable so far) | ~75-100 | ~0.8-1.3% | custom: the same rule at an unwatched level | 3.0 |

Every draft has two pre-declared neighbours.

### Why this order
1. **S01** has the most concrete forced flow: option market makers must re-hedge into a settlement that the contracts
   fix to the opening prints, and the documented size (18.5 bp per monthly expiration, UNVERIFIED) is about six times
   the round trip. Its weakness is that the evidence is one unrefereed paper, read through excerpts.
2. **S02** rests on a peer-reviewed effect with a large in-sample size and a fixed calendar, and nobody has tested it
   since 2016. Its channel (Fed communication) is an information story, with no forced trader behind it.
3. **S03** names a flow (bond-fund investors trading after rate changes, absorbed slowly) from two papers, one
   peer-reviewed. It ranks below S02 because the surprise is the lab's own stand-in.
4. **S04** contains the one documented window for the owner's idea (Hu et al.'s pre-release night before payrolls,
   peer-reviewed), but that window comes mixed with the reaction hour and with a run-up session that has no documented
   premium.
5. **S05** is a peer-reviewed anchoring effect (the 52-week high as a ceiling), moved to a cross-section of only nine
   funds.
6. **S06** is the owner's rule where the newest paper says the pre-FOMC drift now lives; the evidence is one
   unpublished paper against two peer-reviewed nulls, and the test has little power.
7. **S07**: where orders sit is well documented; that a break through a round number pays is shown only in one bank's
   currency orders and in 1990s index papers.
8. **S08**: the owner's other version. The only evidence that speaks to its window directly is a null.
9. **S09**: a liquidity mechanism and bounce statistics, with no return test anywhere.

## The owner's idea (S04 and S08), written as he said it
- **"Switching the day before" (S08):** long SPY in the session before the release, sold at that session's close.
  It never holds the 08:30 number.
- **"Switching the day of" (S04):** the same, plus the night of the number, sold in the 09:30 opening auction of the
  release session. CPI and payrolls come out at 08:30, before the open, and the lab has no pre-market prices, so the
  open is the first chance to sell and this version holds through the number. **Its last segment is exactly H013's
  night-only neighbour** ("close before the release to the open of the release session"; the two differ only on the
  ten Good Friday releases, which H013 skipped). S04 = S08 + that neighbour.
- **How many sessions before (the entry):** one. Every documented pre-announcement window in the notes ends within
  hours of the number (Hu et al.: the previous close to 08:25; Kurov et al.: the last 30 minutes; Lucca and Moench
  2018: from the open of the day before an FOMC statement), and the notes give no multi-day run-up for CPI or
  payrolls. A five-session run-up (a trading week, after Hu et al.'s up-to-six-business-days build-up of uncertainty
  before FOMC) is a neighbour of both drafts, and so is payrolls only.
- **The FOMC version (S06):** for FOMC the statement comes in the afternoon, so a daily rule can hold the night before
  and still be out before the news; that "day of" form is S06's first neighbour. The equity version was left out (see
  the table at the end): the notes rate it WEAKENED, and H005, which holds the same final night, failed its lockbox.
- **No intraday version:** an intraday rule cannot hold overnight, so it cannot be long "leading up to" an 08:30
  number. The only intraday piece left, the session before the release held from 09:30 to 16:00, gives about 144
  trades in 2016 to 2021, below the 300 the intraday history rule asks; S08 tests the same session on 28 years of
  daily bars.
- **Power:** neither draft has much. At the only documented size (about 10 bp on payrolls nights) the expected
  t-statistic of S04 over 1994 to 2021 is about 1.4, and S08's is about zero (my arithmetic, on each draft). The hurdle
  is 3.0. Both are in because the owner asked, and a clear "no" on his idea is worth having.

## Support and resistance (S07, S09, S05)
How each level is computed, from data known at the time:
- **Round numbers (S07):** multiples of $5 in SPY's own price that day, crossed up when one minute's last price is below
  the level and the next minute's is above it. No earlier day is used.
- **Yesterday's low (S09):** the lowest minute low of the previous session, in that session's raw prices, with a stripe
  of one typical one-minute move (the average absolute one-minute change over the previous 20 full sessions). The rule
  stands aside on ex-dividend and split days, when yesterday's raw prices are not on today's scale.
- **52-week high (S05):** at each month-end close, the raw (split-adjusted, not dividend-adjusted) close divided by the
  highest raw daily high of the last 252 sessions, for each of the nine sector funds.

The two intraday drafts test Osler's two order types: stop-loss orders just beyond a level, which should make a break
run (S07), and resting orders at the level, which should make the price stop there (S09). Both judge the level against
the same rule at levels nobody watches, which separates "this level is special" from plain momentum or reversal.

## The creative drafts
- **S01 (transplant):** the derivative-payoff bias at the morning settlement of index options, traded in SPY's opening
  auction. Who trades predictably: option market makers re-hedging as expiring deltas change with time. Why they keep
  doing it: the settlement rule is in the contracts.
- **S03 (intersection):** FOMC windows carry the yield moves, and the moves continue for about 15 days because
  bond-fund investors trade after rate changes and arbitrage capital absorbs them slowly. Why it persists: retail fund
  flows follow rate news, and dealer balance sheets are limited.
- **S07 (transplant):** stop-loss cascades at round numbers, from currency order books to SPY, with a twin that changes
  only how round the level is.
- **S05 (transplant)** and **S09 (transplant)** also have stated mechanisms; see their drafts.

## Dividends, engine by engine (checked in both conventions files)
- **Daily engine** (`research/CONVENTIONS.md`): returns are on total-return prices. The adjusted open is open x
  adj_close / close, so a dividend is credited in the night segment of its ex-date. A rule that holds that night earns
  the dividend and does not feel the price drop; a rule in cash that night has neither. No daily draft needs special
  handling. S01's quarterly trades are SPY's ex-dividend nights, so they rest on Yahoo's dividend adjustment (no second
  source); S01's report must show quarterly and other months separately. The Treasury funds (S03, S06) pay monthly.
- **Intraday engine** (`research/CONVENTIONS-INTRADAY.md`): minute bars are raw prices, and every position is flat by
  the close, so no intraday rule ever earns or loses a dividend. The `overnight` field is a total return, so
  C0 = o[f] / (1 + overnight) is yesterday's close on today's ex-dividend scale. Raw prices of earlier days are not on
  today's scale on an ex-dividend morning. S07 uses only today's prices and needs nothing. S09 uses yesterday's low, so
  it stands aside on ex-dividend sessions (see the first gap listed below).

## Correlated groups
1. **The owner's pair, S04 and S08:** the same calendar and run-up sessions; S04 adds the release night. Their daily
   results are nearly the same series apart from those nights.
2. **The FOMC calendar, S02, S03 and S06:** S02's week 0 (days -1 to +3) contains S06's session (in another fund) and
   every FOMC day (H005's holding); S03 and S06 are disjoint windows on the same calendar in the same fund (TLT). The
   family already holds H005 and H006, both rejected.
3. **SPY on calendar-chosen sessions, S01, S02, S04 and S08:** they share days when events coincide, for example a CPI
   run-up session that is an expiration Friday, or CPI and payrolls sessions inside even weeks (about half of them).
4. **Treasury month-ends:** S03 and S06 hold TLT or IEF on days H007 (TLT, last three sessions of the month) and H004's
   bond leg (IEF) also hold. Both of those bots are in shadow, and H007 is on watch. S06's twin is matched on month-end
   for this reason; S03's report must give the share of its sessions inside H007's windows.
5. **Intraday SPY levels, S07 and S09:** both trade SPY on minute bars, with opposite stories (a break that runs, a
   level that holds). They rarely hold the same minutes, but their daily results move with the same market.
6. **Past-year strength, S05** with the rejected H009 and H022: S05's report must give the share of its monthly picks
   that equal the top three by 252-session return (no returns after the signal needed).

A rough reading: nine drafts make perhaps six or seven independent bets.

## Runs, and the bar a winner must clear
- **Runs if the whole slate is run:** 9 baselines + 18 neighbours = **27 trials**: 21 on the daily engine (S01 to S06
  and S08) and 6 on the intraday engine (S07, S09). Any alternative reading an auditor runs is also a trial (H013
  erratum 1). The three AWAITING_DATA drafts would add 9 more once their data exist; they are not part of the 27.
- **Luck bar (my arithmetic, with the formula in `research/papers/2026-11-28-fair-contests-on-past-data.md`, item 5):**
  the best of 27 independent rules with no edge shows, by luck alone, an annual Sharpe ratio of about 0.38 over 29
  years of SPY data, about 0.46 over the 19 years of TLT data, and about 0.83 over the 6 pre-lockbox years of minute
  data (E_N of about 2.03). Correlation within the groups above makes the effective count smaller and the bar a little
  lower.
- **Gate G9** counts every trial in a family. S02, S04, S06 and S08 join H005, H006 and H013 in `event_risk_premium`.
  S01 joins H010 (and league 1's L01, L11 and L16, if the ledger counts them there) in `options_hedging`. S05 joins
  H022 in `trend_following`. S07 joins league 1's momentum entries in `intraday_momentum`, and S09 the many rejected
  reversal trials in `liquidity_provision`. S03 opens a new family, `post_announcement_drift` (slow reaction to news,
  not a risk premium).
- **What the slate needs from the owner before any run:**
  1. A yes to register more than six new ideas in one week (the lab's rule; nine are counted here), or the slate
     spread over two weeks.
  2. For S07 and S09, the intraday history rule (at least 300 trades over 2016 to 2021) and the three stretches.
     `research/drafts/league-1/APPROVED.md` granted these for league 1 only and says later ideas are "a separate slate
     with its own count".
  3. Registration gives the daily drafts hypothesis ids. H021 has never been used, so the next free ids are H021 onward.

## Awaiting data (not counted toward the 8 to 14)

| Id | Rule in one line | Engine | Notes' verdict | What is missing |
|---|---|---|---|---|
| S10 | On note and bond auction days, IEF or TLT from just after the 13:00 result to the close | intraday | Intraday auction pressure ALIVE (NY Fed 2026; Robeco to 2024); multi-day cycle WEAKENED | Dated Treasury auction calendar with security, deadline and result times (TreasuryDirect, a download) |
| S11 | TLT in the session before each quarterly refunding announcement | daily | ALIVE in-sample (one unpublished paper; Sharpe above 4 reported) | Refunding announcement dates and times (Treasury archive, a download) |
| S12 | SPY on the top fifth of aggregate S&P 500 dividend-payment days | daily | ALIVE (AER 2025, data to 2020, untested since) | Members' dividend payment dates and amounts with point-in-time membership (CRSP or constituent histories) |

## Places where the engines did not let a rule be written cleanly
1. **Ex-dividend flags for intraday rules (S09).** The minute panel's `known` holds `early_close`, `fomc`, `cpi` and
   `empsit` only (`qlab/intraday/panel.py`). S09 must stand aside on each fund's ex-dividend sessions. Ex-dates are
   declared before they happen, so a flag built from the daily file's `dividend` column belongs in `known`, but it is
   not there yet. Until it is, S09 cannot be run as written.
2. **Releases on closed days (S04, S08).** H013's class skips releases that fall on a closed day (Good Friday). These
   drafts need the release mapped to the first session after it, as H013 erratum 1 recommends, so they need a new
   class (`pre_release_run_up`).
3. **Raw highs in the daily panel (S05).** The panel stores adjusted o, h, l and c plus `raw_o` and `raw_c`, but no raw
   high. S05 recovers it as h x `raw_c` / c on the same session.
4. **Custom twins that need the whole event calendar (S01, S04, S06, S08).** The daily runner calls
   `strategy.null_weights(panel, rng)` (`qlab/research/runner.py`), so each class must load the CPI, payrolls and FOMC
   calendars itself to define "ordinary" sessions.
5. **Gate G6 inside the lockbox (S01, S06).** The source samples cover the whole pre-lockbox period (S01: 2003 to 2021;
   S06: 1989 to 2025), so G6 can be judged only in the lockbox, and for S06 only on sessions after 2025-12-31. League
   1's L02 had the same problem.
6. **Intraday custom twins (S07, S09)** re-run the rule's own level logic with the twin's offset. `null_weights` gets
   the rules view of the panel, which is enough: neither rule needs `fill_open` or `last_price`.

## Ideas considered and left out

| Idea | Why it is not in the slate |
|---|---|
| Pre-FOMC drift in SPY (open of the day before to the open of FOMC day, Lucca-Moench 2018's window) | WEAKENED: gone after 2015 (Kurov-Wolfe-Gilbert), confined to press-conference meetings to mid-2018. H005 holds the same final night and failed its lockbox. Daily bars cannot reach the 14:00 exit and intraday rules cannot hold overnight. S06 is the FOMC version where the newest paper says the drift lives |
| Intraday pre-FOMC morning (SPY 09:30 to 13:59 on FOMC days) | About 48 trades in 2016 to 2021, far below the 300 the intraday history rule asks; WEAKENED |
| Intraday "day before" (SPY 09:30 to 16:00 on the session before CPI or payrolls) | About 144 trades in 2016 to 2021, below 300; S08 tests the same session with 28 years |
| Holding the release session after a VIX rise, or only after a quiet morning | H013's day or night neighbour with a filter (H013 REJECTED; H006, a VIX-filtered FOMC day, REJECTED). Not allowed |
| Post-release "vol crush" relief on FOMC or CPI afternoons | A sub-window of the rejected H005 and H013 days; FOMC alone gives about 48 intraday trades |
| "Buy the rumor" before 10:00 releases such as ISM (the one kind of release an intraday rule can be out before) | Needs ISM release dates and times (a download); about 24 a year, so about 144 trades in 2016 to 2021, below 300 even with the data |
| FOMC-cycle even weeks in IEF (Nagel-Xu say the cycle runs through yields) | The same calendar as S02 in a second asset, making four drafts on one calendar; one abstract-level claim. If wanted, it must be added before any slate-2 run, not after S02's result |
| Treasury FOMC-window premium (Hillenbrand's three-day window) | Overlaps S03 and S06; the window's exact days are UNVERIFIED; it describes a realized secular decline in yields, not a flow |
| Announcement-night premium in Treasuries on CPI and payrolls nights (Jones-Lamont-Lumsdaine; Faust-Wright) | H013 moved to bonds; no size in the notes, and a bond fund's few basis points a night are unlikely to clear the 9 bp feasibility bar |
| Monetary momentum (Neuhierl-Weber: drift in the direction of the coming surprise) | Needs fed funds futures or another surprise forecast (a download) |
| The day after a record high (Yuan's attention selling) | Long-only cannot short the dip. The long-only form ("own SPY except the day after a record high") is in the market about 95% of the time, so gate G2 would be decided by the market premium: holding SPY has a t-statistic of only about 2.7 over 1993 to 2021 (my arithmetic from the Sharpe ratio of 0.51 in `PROJECT_STATUS.md`), below the 3.0 a new idea needs. In-sample only; practitioner counts show no penalty |
| Market nearness to the 52-week or all-time high as a timing signal (Li-Yu) | DEAD: failed its comprehensive re-test (Goyal-Welch-Zafirov) |
| Breakout above an N-day high (trading-range break) | DEAD: failed on fresh data (Fang-Jacobsen-Qin 2014); break-even cost 0.22% one way since 1975 |
| Pivot points | No source opened for the formula; no evidence of any kind |
| Breakout above yesterday's high | The same stop-cascade mechanism as S07, at a level with no return evidence; S07 tests it where order clustering is documented |
| Bounce at a round number from above | Osler finds take-profit reactions weaker and shorter than stop-loss ones, and a long-only bounce buys exactly where sell stops start a cascade; S09 tests the bounce story at a self-made level instead |
| Pinning at expiration | CONTESTED; the only post-2015 test found amplification; locating the pin needs open interest |
| Rules conditioned on dealer gamma or 0DTE positioning | Need options open interest (not in the lab) |
| Volatility-managed SPY (Moreira-Muir) | CONTESTED in real time (Cederburg et al.; Liu-Tang-Zhou); public and crowded (volatility-target products exist); long-only without leverage it can only scale down; Barroso-Detzel's working condition needs sentiment data |
| HYG after SPY rises (stocks lead junk bonds) | The lead is documented in the bonds themselves, but a bond ETF's price moves before the bonds it holds and its NAV catches up slowly (regime note, point 4; 2026-11-28 reversal note, topic 3), so the lag sits in NAV, not in the price the lab can trade |
| Credit spreads or Treasury moves as signals for stocks | DEAD as stated, or no evidence found |
| Sector return dispersion as a switch | CONTESTED; untested on sectors; the published signs differ by target |
| Quarter-end window dressing in IWM | WEAKENED since 2001; it happens in the closing print, which intraday rules do not trade, and on daily bars it is a sub-window of the rejected H003's month-end session |
| Russell reconstitution in IWM | No index-level study; pre-2026 schedules not in the lab |
| Tax-loss selling and January in IWM | WEAKENED; practitioner sources only |
| Mid-month and payday flows | CONTESTED: one unpublished paper, one fund-flow study, one unverified website |
| Dividend-month premium moved to ETFs | An untested inference in the notes; the nine sector funds share the same quarterly dividend months, so there is no cross-section, and the months coincide with quarterly expirations |
| Earnings-season premium; mega-cap results in QQQ or XLK | CONTESTED (a dissertation; anecdotes); needs earnings dates (a download) |
| The multi-day Treasury auction cycle (Lou-Yan-Zhang) | WEAKENED after 2010; needs auction dates (S10 covers the intraday form) |
| Re-levering by volatility-target funds as old spikes leave their windows | T0: no source in the notes measures the price impact of that flow |

## Files
`S01-expiration-morning-drift.md`, `S02-fomc-cycle-even-weeks.md`, `S03-post-fomc-treasury-drift.md`,
`S04-pre-release-through-the-number.md`, `S05-sector-52-week-high.md`, `S06-pre-fomc-treasuries.md`,
`S07-round-number-break.md`, `S08-pre-release-run-up.md`, `S09-prior-day-low-bounce.md`; awaiting data:
`S10-treasury-auction-afternoon.md`, `S11-pre-refunding-treasuries.md`, `S12-dividend-payment-days.md`; and `BRIEF.md`.

## Addendum (lead, 2026-11-29): S01's QQQ neighbour

The analyst asked for a check before registration that Nasdaq-100 monthly options settle on a morning price.
Nasdaq's own pages list NDX monthly options as A.M.-settled with expiration on the third Friday of the month
(weekly and other expirations trade as NDXP, P.M.-settled):
https://www.nasdaq.com/NDX_NDXP_Factsheet and https://www.nasdaq.com/nasdaq-100-index-options (search
excerpts; how the opening settlement value is computed was not found). The neighbour stands as written.
