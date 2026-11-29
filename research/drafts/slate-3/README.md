# Slate 3: forced flows on computable calendars, cross-fund leads, odd calendars and two model entrants (PAPER, not registered)

Drafted 2026-11-29 by the mechanism analyst, from `BRIEF.md` in this folder. These are **drafts**, not hypothesis cards:
nothing here is registered, coded or run. All money is pretend money.

**What was and was not read.** Read: the brief; every note in `research/papers/` (the eight written for this slate and
all earlier ones); `STRATEGY_REGISTRY.md`; `RESEARCH_LOG.md`; `PROJECT_STATUS.md`; the cards H003, H004, H007, H011,
H012, H016 and H022; slate 2's README, RECONCILIATION, APPROVED and drafts S01, S05, S07, S09, S10 and S11; league 1's
README, APPROVED and L14; both conventions files; sections 3 to 8 of `docs/MASTER-PROMPT.md`; and, for field names and
the twin and gate contracts, `qlab/cal.py`, `qlab/config.py`, `qlab/strategies/base.py`, `qlab/data/panel.py`,
`qlab/intraday/panel.py`, `qlab/backtest/leak.py`, `qlab/research/gates.py`, `qlab/research/runner.py`,
`qlab/research/cards.py` and parts of `qlab/strategies/incubator.py` and `slate2.py`. For dates and costs only:
`data/reference/quality_report.json` (each fund's first date) and `data/reference/half_spread_bps.json` with its README
(spreads, no prices). Not opened: anything in `research/reports/` or `research/audits/`, and no price file.

Results seen anyway, because they sit in files the brief points to: the headline tables of batch 1, batch 2, league 1
and slate 2 in `RESEARCH_LOG.md` and `PROJECT_STATUS.md` (for example H023 +8.96% a year, rejected by G9 alone; H021
+0.72% a year; L08's round-1 pass). No segment-level, neighbour-level or per-window result of any card was seen. No
setting below was chosen from a result; each one's reason is on its draft.

## The slate, ranked by the strength of the mechanism

Trades and costs are calendar counts or estimates (no prices were read). All eight are daily drafts at the lab's
1.5 bp a side (3 bp a round trip).

| Rank | Id | Rule in one line | Engine | Family | Notes' verdict | Trades a year | Cost a year | Twin | t |
|---|---|---|---|---|---|---|---|---|---|
| 1 | T01 | SPY open to close on days a model risk-control fund must re-lever because an old volatile day leaves its 40-day window | daily | rebalancing_flows | Flow and rule documented (practitioner, ECB); price impact CONTESTED, never measured | ~5-15 (to count) | ~0.15-0.45% | custom: same year, same volatility, no flow | 3.0 |
| 2 | T02 | EFA from the close to the next open after SPY's day session fell at least one standard deviation | daily (near-close) | lead_lag | Overreaction in non-synchronised hours in one peer-reviewed abstract; reversal untested: CONTESTED | ~38 | ~1.1% | custom: coin flip EFA or SPY, same nights | 3.0 |
| 3 | T08 | **Model entrant:** each month the three sectors with the highest walk-forward combination forecast from all nine sectors' last-month returns | daily (monthly) | forecast_combination | Industries lead: CONTESTED (linear re-test weak, LASSO and forest find out-of-sample power) | ~12 entries | ~0.1-0.3% | custom: random three sectors | 3.0 |
| 4 | T03 | SPY over the session after the mid-month payday (the 15th, or the session before it) | daily | month_payment_cycle | One unrefereed paper (t about 3) that reports its own decay: CONTESTED | 12 | 0.36% | custom: same weekday and year, ordinary sessions | 3.0 |
| 5 | T04 | SPY from the last sale that settles before a quarterly tax date to that date's close | daily | month_payment_cycle | ALIVE in money markets (Fed notes); in stock returns a 1996 dissertation and conflicting practitioners: CONTESTED | 5 | 0.15% | custom: same month, ordinary position | 3.0 |
| 6 | T07 | **Model entrant:** SPY/IEF split by an equal-weight vote of LQD's last month and the T-bill rate against its 12-month average | daily (monthly) | forecast_combination | Single predictors DEAD except the T-bill rate (tiny); LQD lead one practitioner test; votes untested | ~5-7 | <0.2% | custom: weights permuted within each year | 3.0 |
| 7 | T05 | SPY open to close on VIX settlement Wednesdays (from 2007) | daily | options_hedging | Settlement-print distortion CONTESTED; any index effect untested | 12 | 0.36% | custom: other Wednesdays, same year | 3.0 |
| 8 | T06 | SPY within seven days of each new moon (mean-phase formula), cash around full moons | daily | calendar_behavioural | WEAKENED (partly survived to 2008; weak in the S&P 500 to 2018) | ~12.4 | 0.37% | shift | 2.0 |

Every draft has one or two pre-declared neighbours (T03, T05 and T07 one; the others two).

### Why this order
1. **T01** has the most concrete forced flow: a published index rule (exposure = 10% / the higher of 20- and 40-day
   volatility, cap 125%), assets in the hundreds of billions, and a buy that arithmetic makes predictable a day ahead.
   Its weakness: nobody has measured the price effect, and predictable flow gets front-run.
2. **T02** rests on a peer-reviewed finding about who sets a foreign fund's price while its markets are shut, and a
   permanent cause (time zones). Whether the overreaction reverses is not in the source.
3. **T08** combines two peer-reviewed literatures (slow diffusion of industry news; equal-weight combination forecasts),
   with no tuning parameter. Nine coarse funds are its handicap.
4. **T03** names the payer and the day (payroll on the 15th, plan money invested the next day), but its only source is
   unrefereed and says the effect faded.
5. **T04** has a forced cash need of documented size and a peer-reviewed mechanism (the settlement lag sets the selling
   day), but corporate taxes may be paid from cash, not stock sales.
6. **T07** is a slow-information story with weak members.
7. **T05**'s event is forced by contract, but its link to SPY is the author's reasoning (T0) and the documented effect
   lasts seconds.
8. **T06**'s mechanism is mood, and its power is about nil (expected t of the lunar part about 0.4, on its draft).

## The brief's four topics, and the technical points
- **Forced and scheduled flows (topic 1):** T01 (volatility-target re-levering from the lab's own prices), T03 (payday
  and the 15th), T04 (estimated-tax and April dates), T05 (VIX settlement mornings); Treasury coupon and principal dates
  are T09, AWAITING_DATA. Social Security Wednesdays and futures rolls were left out (table below).
- **Who moves first (topic 2):** T02 (US hours lead foreign funds whose markets are shut) and T08 (sectors lead sectors).
- **Odd calendars (topic 3):** T06 only. Every other calendar in the notes either has too few events for gate G1 (one or
  two a year: Lunar New Year, Diwali, High Holidays, Ramadan, daylight-saving weekends, the October-April Treasury
  season) or is rated DEAD.
- **Model entrants (topic 4):** T07 (a vote with no fitting) and T08 (fitted). **T08 is walk-forward:** refits at the
  close of every December from 2003, each on data up to that close only, used for the forecasts of the following year;
  procedure (81 one-predictor OLS lines, averaged), features (last-month returns of the nine sectors), settings and
  refit dates are fixed on the draft. Nothing is fitted once on 1993 to 2015 and scored from 1993. The implementer should
  add a planted-look-ahead unit test (the same model fitted on the whole sample) and confirm that G0 catches it.
- **Calendars computed by the lab, with their holiday rules on the drafts:** payday (T03), tax dates and the settlement
  cycle (T04), VIX settlement Wednesdays (T05), mean new moons (T06). Two rest on the author's knowledge and must be
  checked against a public page before registration, with no download: the VIX rule (Cboe's expiration list) and the
  lunar formula (two dates on T06). T04 states the IRS business-day and pandemic-postponement differences it does not
  model.
- **No intraday draft.** Every intraday idea with a mechanism fell short of league 1's 300-trade history rule over 2016
  to 2021 (month-end currency fix on EFA about 36 trades, VIX settlement mornings about 72) or had no direction to trade
  (the Treasury 3 p.m./4 p.m. strike outside month-end; the post-2015 gold auction). League 3 would be empty. Any later
  intraday draft must follow conventions 1.5: the tie tolerance for levels built from another day's prices (section 2)
  and `known["ex_dividend_or_split_<SYMBOL>"]` for stand-aside days.

## Correlated groups
1. **Mid-month SPY sessions, T03, T04 and T05:** the payday session (about the 16th), the tax window (about the 12th to
   15th, or a later session when the 15th is closed) and the VIX Wednesday (the 14th to 21st) overlap in some months;
   when the 15th falls on a weekend, T03's held session and T04's tax date are the same session.
2. **SPY on chosen sessions, T01, T03, T04, T05 and T06:** T06 is in the market half the time, so it shares about half of
   every other draft's sessions.
3. **The model entrants, T07 and T08:** one family, monthly decisions, the same holding dates; T07 holds SPY or IEF,
   T08 sectors, so their returns move with the same market.
4. **Graveyard neighbours:** T02 against H002 (SPY nights after down days; T02's twin uses SPY's night as the
   yardstick); T03 and T04 against H003 (their twins exclude month-turn sessions); T05 against H010 and H021 (different
   settlement and segment).

A rough reading: eight drafts make perhaps six or seven independent bets.

## Runs, and the bar a winner must clear
- **Runs if the whole slate is run:** 8 baselines + 13 neighbours = **21 trials**, all on the daily engine. Any
  alternative reading an auditor runs is also a trial. T09 would add 3 once its data exist.
- **Luck bar (my arithmetic, fair-contests note item 5):** the best of 21 independent no-edge rules shows by luck an
  annual Sharpe ratio of about 0.36 over 29 years (SPY drafts), 0.43 over 20 years (T02, T07), 0.45 over 18 years (T08)
  and 0.50 over 15 years (T05) (E_N about 1.92). Correlation within the groups makes the effective count smaller.
- **Gate G9 families:** T01 joins H004 in `rebalancing_flows`; T03 and T04 join H003 and H009 in `month_payment_cycle`;
  T05 joins H010 and H021 (and league 1's entries if counted there) in `options_hedging`; T06 joins H011 and H016 in
  `calendar_behavioural`; T02 opens `lead_lag` and T07 and T08 open `forecast_combination`.
- **Before any run (for the lead):**
  1. Eight new ideas in one week, past the lab's limit of six: whether the owner's instruction covers this is the
     owner's or the lead's call; this draft does not assume it.
  2. A signal-only count for every draft (no returns), as for slate 2. T01, T07 and T08 have no count yet and need
     G1's 60 trades.
  3. The two public-page checks above (VIX rule, lunar dates).
  4. New classes for all eight; registration gives the next free hypothesis ids (H029 onward, if H021 and H023 to H028
     are the last used).

## Awaiting data (not counted toward the 8 to 14)

| Id | Rule in one line | Engine | Notes' verdict | What is missing |
|---|---|---|---|---|
| T09 | TLT over the largest mid-month Treasury coupon and principal payment days and the session after | daily | CONTESTED, because untested (the dividend analogue is ALIVE, AER 2025) | Daily coupon and principal amounts on marketable Treasuries (Daily Treasury Statement or TreasuryDirect security terms, a download) |

## Places where the engines did not let a rule be written cleanly
1. **T02 trades one fund and reads another near the close.** The class lists EFA and SPY (the twin holds SPY) and
   declares `near_close_proxy = True`; its benchmarks are EFA and SPY.
2. **Custom twins need state the class must compute itself:** T01's model volatility, T03's and T05's event calendars
   (as slate 2's twins load FOMC, CPI and payrolls dates), T04's month positions.
3. **Walk-forward fits inside `weights()` (T08).** The daily look-ahead test tries only a dozen dates; the planted test
   above is the real guard.
4. **Neighbours get no twins** under the runner (`evaluate(..., full=False)`), so the neighbours' twin definitions never
   enter a gate, as in slate 2.
5. **IRS business days are not NYSE sessions (T04);** the draft uses the NYSE calendar and lists the differences.

## Ideas considered and left out

| Idea | Why it is not in the slate |
|---|---|
| Social Security payment Wednesdays | No study of any market effect; benefits (about $35bn a Wednesday) are mostly spent; the only evidence is one-off stimulus checks moving retail-heavy stocks, not index funds |
| The 1st of the month as a payday | The turn of the month (H003) is REJECTED |
| Quarterly equity-futures roll week | It is the quarterly option-expiration week, so a roll-week SPY rule is H010 (REJECTED) in March, June, September and December only: a filter on a rejected card |
| Treasury-futures roll | Falls at month-end, inside H007's and H004's windows; exact days need CME's calendar (a download) |
| Volatility-target de-levering, bought at the close | Fires on large down days: "buy after a fall", the family of H002, H008, H019 and H020, all REJECTED |
| Risk-parity deleveraging; CTA trigger levels | The first is buy-after-a-fall again; the second is trend-following (H022, H026 REJECTED) and WEAKENED (front-run) |
| Leveraged-fund rebalancing beyond the close | WEAKENED; nothing documented beyond the tested late-day story |
| Corporate tax drains in SHY | SHY moves a few basis points a day; the effect could not clear the 9 bp bar |
| Lunar New Year before EEM; Diwali and wedding-season gold; High Holidays; Ramadan; daylight-saving weekends | One or two events a year (about 19 Lunar New Years in EEM's history), below G1's 60 trades, as H016; High Holidays and daylight saving are DEAD, Ramadan's sign is state-dependent, Indian gold has no price test |
| October-high, April-low Treasury season; autumn-safe, spring-risky fund flows | One decision a year, as H016 (INSUFFICIENT_DATA) |
| Month-end currency fix and EFA or EEM | Intraday: about 36 trades in 2016 to 2021 against 300; daily: inside the month-end windows already traded |
| Treasury 3 p.m. / 4 p.m. strike | Only volume is documented; the month-end form is a sub-window of H007 (run); on other days there is no direction |
| GLD around the London gold auction | The leak was documented before the 2015 reform; nothing after it; no direction to trade |
| Stocks lead HYG or LQD | The lag sits in the bonds' NAV, not in the fund price (lead-lag note, point 5) |
| Sector overnight co-movement as a signal | One paper; the sign is not on the page |
| Oil, metals, the dollar leading stocks | Not in the lab's data; oil is DEAD in the 2024 re-test |
| US leading foreign markets monthly | Out of sample only in recessions; as a timing rule it would behave like the rejected H022 |
| A frozen machine-learning timing model | The one frozen design found failed after costs (Allen-Karjalainen); complex models reduce to volatility-timed momentum (Nagel), close to H022 |
| A vote containing trend or band rules | Members would include rejected rules or their neighbours (H022's 12-month average), which the brief forbids |
| Anything on the FOMC cycle | The brief forbids building on H023's calendar |

## Files
`T01-risk-control-relevering-day.md`, `T02-foreign-fund-night-after-us-fall.md`, `T03-mid-month-payday.md`,
`T04-tax-date-settlement-window.md`, `T05-vix-settlement-wednesday.md`, `T06-new-moon-half.md`,
`T07-two-signal-vote-spy-ief.md`, `T08-sector-lead-lag-combination.md`; awaiting data:
`T09-treasury-coupon-reinvestment-days.md`; and `BRIEF.md`.

## Addendum (lead, 2026-11-29): the two calendar checks asked for before registration

- **T05, VIX settlement dates.** The draft's four steps match the published exception cases: Tuesday
  2019-03-19 (the April 2019 S&P 500 expiration moved to Thursday 18 April for Good Friday, and settlement is 30
  days before it) and Tuesday 2024-06-18 (Juneteenth fell on the Wednesday). Sources (search excerpts):
  https://macroption.com/vix-expiration-calendar and https://www.cboe.com/notices/content/?id=59779. The rule stands.
- **T06, mean new moons (Meeus 49.1).** Recomputed by hand: k = 0 gives JDE 2451550.098 (2000-01-06 14:20), and
  k = 259 gives JDE 2459198.520 (2020-12-15 00:29 UTC, New York date 14 December 2020), as the draft says.
