---
id: H044
title: 'Stack 3: own five equity index funds from November to April only (the Halloween effect), cash from May to October'
family: calendar_behavioural
status: CARD
novelty: replication
engine: daily
strategy: halloween_funds
params:
  funds: [SPY, DIA, QQQ, IWM, EFA]
  first_month: 11
  last_month: 4
'null': shift
t_hurdle: 2.0
gates: v2
benchmarks:
- SPY
- EFA
post_publication_from: '2017-05-01'
neighbors:
- label: 'EEM added (six funds, 1/6 each; scored on its own window, which starts 2003-04-14)'
  params:
    funds: [SPY, DIA, QQQ, IWM, EFA, EEM]
- label: 'SPY only (scored on its own window, which starts 1993-01-29)'
  params:
    funds: [SPY]
- label: 'October to April (in one month earlier: bought at the close of the last session of September)'
  params:
    first_month: 10
- label: 'November to March (out one month earlier: sold at the close of the last session of March)'
  params:
    last_month: 3
sources:
- research/drafts/stack-3/APPROVED.md (the owner's words of 2026-12-13)
- research/papers/2026-12-12-stack-catalog-cross-asset-fund-signals.md (XA15 Halloween, ALIVE; XA04, XA13, XA16 and the rest of the fund catalog)
- 'Andrade, Chhaochharia and Fuerst (2013), "Sell in May and Go Away" Just Won''t Go Away, Financial Analysts Journal 69(4):94-105, doi 10.2469/faj.v69.n4.4 (abstract opened by the catalog scout: out of sample, 37 countries, November-April about 10 points a year above May-October; information ratio 0.34 for 0%/200% timing)'
- 'Zhang and Jacobsen (2021), Journal of International Money and Finance 110 (carried over in the catalog: out of sample September 1998 to April 2017, the rule beat buy-and-hold in 30 of 37 countries); H016''s source'
- research/papers/2026-12-12-stack-catalog-stock-price-signals.md (SP01, SP03, SP18, SP19: the stock candidates scored below)
- research/papers/2026-12-12-stack-catalog-stock-events-and-composites.md (SE05, the dividend month premium)
- research/papers/2026-12-11-strongest-untested-long-only-effects.md (the effects that need data the lab lacks)
- research/drafts/stack-3/power/ (the G9 bar from the ledger, and the power simulation on made-up prices)
- research/reports/H042/prelock.md and research/reports/H043/prelock.md (what earlier stacks reported; H042 reported no sleeve on its own)
- research/CONVENTIONS.md (segments, closing-auction fills, cash, costs, trades)
memory_checked: [H016, H042, H041, H043, H003, H011, H034, H022, H026, H009, H036, H023, H004, H007, H037, D03, D08, D09]
registered: '2026-12-13'
---

## Why this card exists

On 2026-12-13 the owner asked for Stack 3 to be tested the same day, choosing "the highest HONEST chance of passing
the lab's gates ... choosing well before the test, never tuning after it" (`research/drafts/stack-3/APPROVED.md`).
Stacks 1 and 2 (H042, H043) mixed many public signals and failed; his words ask for one effect, chosen by a written
score before any return is computed. This card is that choice. It takes one of the six card slots of the sprint of
2026-12-19. With H043's slot, that sprint may start at most four new cards.

Nothing in this card was computed from lab returns. The only numbers taken from lab files are fund start dates,
session counts and coverage (timing and coverage checks), and the gate G9 bar, which comes from Sharpe ratios already
in the trial ledger. Effect sizes are the papers' figures. The power estimates come from simulations on made-up
prices (`research/drafts/stack-3/power/`).

## Notes: how Stack 3 was chosen (the scoring table and the reason for the pick)

### The bar every candidate has to clear

Under gates v2, G2 only asks for a positive mean after costs. The real bars are G3 (beat the coin-flip twins with
p at most 0.05) and G9 (deflated Sharpe ratio at least 0.95). G9 counts every trial in the card's family. Computed
from the ledger with the lab's own `stats.dsr` (`power/g9_hurdle.out.txt`), it needs this yearly Sharpe ratio on the
strategy's own excess return:

| Window the data allows | New family | trend_following (13 trials) | calendar_behavioural (6) | event_risk_premium (32) |
|---|---|---|---|---|
| Stocks, 2017-01 to 2021-12 (5 years) | 1.27 | 1.57 | 1.46 | 1.70 |
| Funds, 2001-08 to 2021-12 (this card, 5,120 sessions) | about 0.6 | about 0.75 | **0.72** | about 0.9 |
| Funds, 1993-02 to 2021-12 (SPY alone) | 0.53 | 0.65 | 0.61 | 0.84 |

So G9 is a demand for a t-statistic near 3 on the strategy's own excess return, whatever the window. A long-only
stock portfolio is expected to show a Sharpe ratio near 0.4 to 0.6, so on the lab's five years of stock data it
clears 1.27 only by luck. That one fact decides most of the table below.

### The scoring table

Scores run from 0 (worst) to 3. (a) is the evidence after publication and out of sample, from the lab's literature
notes. (b) is the expected edge after realistic costs. (c) is whether the lab already holds the data point-in-time
with no survivorship bias. (d) is power: the longest window, the edge the gates need over it, and the chance of
clearing G3 and G9. The last column is the chance of passing every deciding gate. It is weighted over the effect being
at full published size, half that size, or zero, so it is a rough figure (ARITHMETIC, labelled as such).

| # | Effect | Universe, window | (a) after publication | (b) edge after costs | (c) data held | (d) power | Honest chance |
|---|---|---|---|---|---|---|---|
| 1 | **Halloween: own equity funds November to April, cash May to October** (catalog XA15) | 5 equity index funds, 2001-11 to 2021-12, 20 seasons and 2 months | **2**: ALIVE (weak). Two peer-reviewed out-of-sample tests held: 37 countries (Andrade et al. 2013) and 1998-2017, where it beat buy-and-hold in 30 of 37 countries (Zhang-Jacobsen 2021). One practitioner page calls global results "significantly negative". No test after 2017. Weak mechanism | **3**: about 2.5 points a year over a random six-month hold at the published size; 10 trades a year at 1.5 bp a side, about 0.05% a year | **3**: Yahoo fund files, complete for every session of the window (checked); index funds have no survivorship issue | **1**: G9 needs Sharpe 0.72 against about 0.48 expected at the published size. Simulated at that size: G3 passes 30%, G9 13%, both 8% | **about 3%** |
| 2 | 12-1 price momentum, long-only top fifth (SP01) | top 200, 2017-01 to 2021-12 | **1**: WEAKENED. US momentum's Sharpe fell from 0.85 before 2000 to 0.08 after (one gross test); profits continued in the 1990s (Jegadeesh-Titman 2001) | **1**: about 0 to 2% a year over random stocks of the same riskiness; about 0.2% a year to trade | **2**: held from 2016 with departed members kept, but the 12-month lookback leaves 5 years | **0**: G9 needs Sharpe 1.27 to 1.57; G3 needs about 4 to 5 points a year over volatility-matched twins | under 1% |
| 3 | Residual momentum (SP03) | top 200 | **2-3**: ALIVE. In sample t 8.2 (1930-2009); out of sample only by the originating group; no US large-cap test after 2015 | **2**: monthly, medium turnover | **1**: its 36-month regression gives a first full value in 2019-01, so 3 years. A shorter regression is not the published signal | **0**: G9 needs about 1.6 over 3 years | under 1% |
| 4 | Low risk: low volatility or betting against beta (SP19, SP18) | top 200 | **2**: SP19 ALIVE (short side mostly); SP18 CONTESTED | **1**: long-only earns nothing against volatility-matched twins by construction (the twins are drawn from the same volatility fifth); long-short pays borrow on the jumpy leg | **2**: held, but SP19's 2017-2021 result was seen as an H043 sleeve (-0.78% a year), and beta needs 3 years (first value 2019) | **0**: as row 2 | under 1% |
| 5 | Dividend month premium (SE05) | top 200, 2017-2021 | **2**: ALIVE in sample (t 16 to 2011) and abroad; no US test since. Relatives D03 rejected, D08 failed its 2022-2026 final (twins p 0.39) | **2**: about 0.4% a month published | **2**: held, but its result on exactly these years was seen in H043 (+1.74% a year alone). Choosing it now would be choosing on a seen result | **0**: G9 needs 1.44 | under 1%, and not a fair pick |
| 6 | Sector momentum on the nine SPDRs (XA04) | 1999-2021 | **1**: CONTESTED. The ETFs trailed equal weight in 2003-2010; momentum is subsumed by factor momentum; "stopped working around 2000" is unverified | **1**: small | **3** | **1**: G9 needs about 0.73 against about 0.45 for a long-only sector basket. Relatives H026, H009 and H036 were rejected | about 1% |
| 7 | Volatility-managed SPY (XA16) | 1993-2021 | **1**: CONTESTED. Real-time versions usually earn lower Sharpe ratios (Cederburg et al. 2020) | **1**: small | **3** | **1**: always invested at varying size, so time-shift twins test little. G9 needs about 0.55 to 0.6 against about 0.5 | about 1-2% |
| 8 | Any of rows 2-4 over a long survivorship-free history | S&P 500 members, 1996-2021 | **2-3**: as rows 3 and 4 | **2**: long-short, about 2-4% a year before borrow | **0**: no stock prices before 2016. No free source is known (PROJECT_STATUS, Needs you 00d); a university database or a paid vendor would be needed | **2**: G9 needs about 0.55 to 0.7 over 25 years against an expected 0.3-0.5 for a long-short book | about 3-5%, if the data existed |

The 2026-12-11 note ranks three more untested effects, each needing data the lab lacks: market-wide dividend-payment
pressure (constituents' payment dates), gains before the Treasury's quarterly refunding announcement (the announcement
dates), and Treasury-curve carry (FRED yields). None scores higher than row 8 once G9 is counted. At its published
size, the refunding effect would give a t of about 2.2 against the roughly 4 that G9 asks in its family. Its sessions
also overlap the rejected H027.

### The pick, and why

**Row 1, the Halloween effect on the lab's equity index funds.**
- It has the highest honest chance among effects the lab can test today. That chance is still small, about 3%.
- Its only rival is row 8, at about 3-5%. That needs pre-2016 stock data the lab does not have, and it is not clearly
  better, so (c) breaks the tie.
- Among calendar and fund effects it has the best out-of-sample record. The catalog calls it "the one with
  peer-reviewed out-of-sample tests that held (published 2013 and 2021)".
- It fits the owner's preferences: slow (two decisions a year), long-only, and cheap. On the least-watched
  universe: it uses IWM (small companies) and EFA (stocks outside the US), the least-watched index funds whose data
  allow a long common window.
- It is not a rescue:
  - H016 (the same idea on SPY) is INSUFFICIENT_DATA, never run.
  - In H042, XA15 was one of eleven sleeves of a stack that was judged only as a whole. No result for XA15 alone was
    computed or reported.

**What changed since H016 said "running it would only add a trial to the ledger".**
- Under gates v2, G2 no longer asks for a t of 3.
- Five funds give G1 its 60 trades: 105 here.
- G9 now carries most of that old bar. This card says so plainly: at the published size it passes about one time
  in twelve.
- The owner asked for the best honest candidate, tested today. This is it, and a pass would mean something: by the
  same simulation, a rule with no edge passes G3, G9 and G5 together 0.7% of the time.

**Why five funds and this window.**
- The lab's twins shift the whole position pattern in time. If a fund's data started inside the window, a twin
  could hold that fund before it existed and earn nothing there. That makes the twins look worse and the test too
  easy.
- So every fund must trade over the whole scored window. The window starts at EFA's first close (2001-08-27); the
  first held night is 2001-11-01.
- EEM would push the start to 2003-04-14 and cost two seasons. On made-up prices at the published size, the
  six-fund, 18-season version clears G3, G9 and G5 together 6.0% of the time, against 9.3% for these five funds over
  20 seasons. EEM is a neighbour instead.
- SPY alone would give 28 seasons but only 28 trades, under G1's 60.

## Originality and the graveyard

- **H016** "Hold stocks November to April only" (calendar_behavioural, INSUFFICIENT_DATA, 0 trials). This card is
  its idea on five funds, with a new id, as the rules require. H016 is not edited.
- **H042** (REJECTED) held XA15 (November to April on SPY, EFA and EEM) as one of eleven equal-risk sleeves, judged
  only as a stack. No per-sleeve result was computed (its report and `prelock.json` hold none), so nothing about this
  rule alone was seen.
- **Calendar rules already rejected:**
  - H003: turn of the month;
  - H011: the session before a holiday;
  - H034: new moons;
  - H013, H025, H028: CPI and payrolls;
  - H005, H006, H023, H027: the FOMC;
  - H010, H021: option expiry;
  - H031: the mid-month payday;
  - H032: tax dates;
  - H033: VIX settlement.

  Each holds a few sessions a month. None holds a fixed half of the year, and none is this rule with a filter.
- **H004 and H007** (SHADOW) trade month-ends. This card holds whole months, including every month-end from November
  to April, so their sessions are inside it, but its return is the whole season.
- **Novelty:** a replication, on the lab's funds, of a published effect whose out-of-sample record ends in April 2017.

## Mechanism

The mechanism is the weakest part of this card, and it is said here first.
- Andrade et al. (2013) attribute the effect to seasonal risk aversion: investors bear less risk, and demand more
  reward for it, in the summer months. Their abstract finds the same seasonal pattern in the size, value, carry,
  volatility and credit premiums.
- Earlier explanations (vacations, year-end and January flows of money into stocks) are not from papers opened by the
  lab and are not relied on.
- No trader is forced or paid to buy in November or sell in May. The case rests on the out-of-sample record: the
  pattern kept showing in countries and years its first authors never saw.
- Who is on the other side: holders who keep a constant exposure through the year, and buyers in the summer months.
  Why it could persist: bearing the risk of a full calendar year is cheaper for a patient holder than timing it.
  Taking the other side costs a summer of equity premium, which is the price this rule pays.

## Prediction

When the session's calendar month is November to April, holding the five funds earns more, after costs and in excess
of the T-bill rate, than the same six-month holdings placed at other times of the year. In numbers:
- the strategy beats its 2,000 time-shifted twins with p at most 0.05 (G3);
- its deflated Sharpe ratio is at least 0.95 in the calendar_behavioural family, which here needs a yearly Sharpe ratio
  of about 0.72 or more (G9);
- every other v2 gate is met.

All of this is over 2001-08-27 to 2021-12-31, net of costs.

## Rules

### R1. Data
- The lab's stored daily files for SPY, DIA, QQQ, IWM and EFA (`qlab.data.store`), as every fund card reads them: the
  fund engine's night and day segment returns, dividends included, under `research/CONVENTIONS.md`.
- Cash earns the T-bill rate as in the conventions.
- The calendar is the exchange calendar (`qlab.cal`, New York). A session's month is its New York calendar month.

### R2. The scored window
- The window is the runner's own for a fund card: from the first session on which all five funds have a stored close,
  to 2021-12-31.
- EFA's first close sets the start, 2001-08-27, so the window runs from 2001-08-27 to 2021-12-31: 5,120 sessions.
- Nothing is held before the first November session in the window.
- Each neighbour is scored on its own window, by the same rule (`runner.neighbour_panel`).

### R3. Positions: the sessions whose returns are earned
- **In season.** For every session d whose month is November, December, January, February, March or April (months
  `first_month` to `last_month`, wrapping over the year end), the strategy holds 1/n of capital in each listed fund over
  both segments of d. Those are the night from the previous session's close to d's open, and d's day from the open to
  the close. n is the number of listed funds: 5 in the baseline.
- **Out of season.** For every other session it holds nothing; the capital earns the T-bill rate.
- **As trades.** Each fund is bought in the closing auction of the last session of October and sold in the closing
  auction of the last session of April.
  - First entry: the close of 2001-10-31. Last full exit: the close of 2021-04-30. Last entry: the close of 2021-10-29.
  - The season that starts then is cut at the window's end, 2021-12-31, so that position is still open there.
- **Weights.** As on every fund card, the weights are fixed fractions held in each segment (1/5 each). The engine
  charges costs only when a weight changes, so no trades within the season are charged.
- **No price is read.** The rule never reads a price, volume or any other series to decide. It depends on the calendar
  alone.

### R4. Costs
- The lab's fund CostModel: 1.5 bp a side for each of the five funds and for EEM (0.5 bp half-spread plus 1 bp of
  slippage).
- G4 doubles every cost.

### R5. Missing data
- The engine's rule applies: a weight on a fund without a return in a segment is set to zero and counted
  (`zeroed_weights`).
- On this window no such segment is expected. Every session has a stored close for all five funds (checked
  2026-12-13, coverage only).
- The build must report the count. A nonzero count is a finding to explain before the counted run.

### R6. How it runs
- `qlab research run H044` in the live folder, after the build is merged. It refuses an uncommitted card, code or data
  file.
- The fund runner applies:
  - G0, the scramble test;
  - G1 to G10 under v2;
  - the four neighbours, metrics only;
  - the slices: development 2001-08-27 to 2015-12-31, validation 2016-01-01 to 2021-12-31, and after publication
    from 2017-05-01.

## When each input is known

The months of every session are known years ahead: the exchange calendar is fixed in advance, apart from rare
closures, and those only move which session is "the last of October". The rule reads nothing else. The closing auction
is reached with an order placed before the auction's cutoff, as on every closing-auction card.

## Check dates (timing and coverage only, checked 2026-12-13 from the calendar and the stored files; no return read)

- Window: 2001-08-27 to 2021-12-31, 5,120 sessions; 2,512 of them in season (49.1%).
- Entries (closes): 21, from 2001-10-31 to 2021-10-29. In 2012 the last October session is 2012-10-31: the exchange was
  closed on October 29 and 30.
- Exits (closes): 20, from 2002-04-30 to 2021-04-30.
- First session held: 2001-11-01. Last: 2021-12-31.
- Trades for G1: 5 funds x 21 seasons (the last one cut at the window's end) = 105.
- Coverage: SPY, DIA, QQQ, IWM, EFA and EEM each have a stored close on every session of their windows.

## Baseline parameters and why

- `funds: [SPY, DIA, QQQ, IWM, EFA]`: every equity index fund the lab holds whose data begin by 2001. EEM is left out
  of the baseline only because its later start would cost two seasons (see the Notes).
- `first_month: 11`, `last_month: 4`: the published definition, November to April.
- Equal capital, 1/5 each: the published rule holds the market. Equal shares need no estimate from data.

## Coin-flip twin (G3) and this card's noise test

**The twin.**
- The lab's time-shift twin (`stats.shift_twins`, 2,000 twins, seed 3): the whole position pattern, slid round in time
  by a random number of whole sessions (5 to T-5).
- Each twin holds the five funds for the same six-month stretches, at another phase of the year.
- Every fund trades over the whole window, so no twin holds a fund before its data begin.

**A known strictness.**
- A twin slid by close to a whole number of years holds nearly the same months as the rule. About half of those beat
  it by chance even when the effect is real.
- This caps G3's power. On made-up prices at the published size, G3 passes about 30% of the time. The card accepts
  that, because the twin is the lab's standard for every fund card.

**The noise test of this card (runs after the build, before the counted run).**
- 200 chance rules, built from the same five funds over the same window, costs and gates.
- Each chance rule cuts the years into twelve-month blocks running November to October. In each block it holds the
  five funds (1/5 each) for six consecutive calendar months, starting at month o of the block: o = 0 is November, and
  o = 6 is May. o is drawn uniformly from 0 to 6, afresh for every block. Random numbers are seeded [44, c] for chance
  rule c.
- The first block starts at the window's first November (2001-11). The last block is cut at 2021-12-31.
- Each chance rule is judged by G1, G2, G3 (2,000 twins), G4, G5 and G9, with G9 counted in this card's family at this
  card's trial count.
- **Pass:** at most 5% of the chance rules (10 of 200) clear all six. That shows the gates are not too easy for this
  shape.
- **If it fails:** the counted run does not happen, and the owner is told.
- The result is a ledger verdict row (NOISE-H044), not a trial.

## Neighbours (four, declared now)

1. EEM added: six funds, 1/6 each, on the six-fund window from 2003-04-14.
2. SPY only, on its own window from 1993-01-29: the classic single-market rule, 28 seasons.
3. October to April: in one month earlier.
4. November to March: out one month earlier.

G7 asks that all four are positive after costs and that their median mean is at least half the baseline's.

## Gates (v2) and what each needs here

- **G0:** decisions unchanged under the scramble test. This should hold, since the rule reads only the calendar.
- **G1:** at least 60 trades and 10 years. Here 105 trades over 20.3 years.
- **G2:** mean excess return after costs above zero.
- **G3:** twins p at most 0.05.
- **G4:** mean above zero at doubled costs.
- **G5:**
  - development (to 2015-12-31) and validation (2016 to 2021) both positive;
  - at least 55% of active years positive. Every calendar year is active: it holds January to April and November to
    December;
  - no single year above 40% of the total profit.
- **G6:** positive after 2017-05-01, the end of the latest out-of-sample test (Zhang-Jacobsen 2021, to April 2017).
- **G7:** as above.
- **G8:** alpha against SPY and EFA, reported only.
- **G9:** deflated Sharpe ratio at least 0.95 in calendar_behavioural: the 6 earlier trials plus this card's 5. That is
  a yearly Sharpe ratio of about 0.72.
- **G10:** a batch of one, so q is G3's p.

## What the evidence says to expect (written before any result)

**At the published size** (the 37-country gap of about 10 points a year, half of it earned over a random six-month
hold):
- the held half earns about 5.7% a year over cash at about 12% volatility: a Sharpe ratio near 0.48;
- G3 passes about 30% of the time, G9 about 13%, and both about 8%.

**At half that size**, both pass about 2% of the time. **With no effect**, 0.7%.

**The edge each gate needs:**
- G9 needs about 8.6% a year over cash from the held half. That is roughly twice the published gap: at a 20-point gap
  it passes 44% of the time.
- G2 needs only the held half to beat cash. At the published size that happens about 97% of the time.

**The most likely result is REJECTED, failing G9 and perhaps G3.** The honest chance of passing every deciding gate
is about 3%. (These are simulations on made-up prices with the papers' figures; ARITHMETIC, `research/drafts/stack-3/power/`.)

## Costs, capacity, data

- **Costs.** 10 trades a year at 1.5 bp a side: under 0.05% a year. G4 doubles that.
- **Capacity.** Very large: five of the most-traded funds, at the closing auction.
- **Data.** Held and complete (R5). No download, key, purchase or sign-up is needed.

## Why it may fail

1. **G9's bar.** It needs about twice the published gap. The US effect may be weaker than the 37-country average.
2. **G3's strictness.** Twins that hold nearly the same months beat the rule by chance about half the time.
3. **Decay.** The effect was published in 2002 and again in 2013, and it is folk wisdom ("sell in May"). Practitioners
   report negative global results out of sample.
4. **A few seasons decide it.** The held half contains November 2008 to March 2009 and February to March 2020. The
   cash half misses summer rallies. Twenty seasons are few, and the funds move together, so this is closer to 20
   observations than to 105.
5. **The mechanism is weak** (see Mechanism).

## Tombstone

- **Judged once.** The counted run waits for this card's noise test (at most 5%) and for the v2 noise tests in force
  (`runner.check_v2_in_force`). If either fails, the card waits for the owner.
- **If it fails any deciding gate:**
  - It is REJECTED and written up, and **Stack 3 stops**.
  - No second Halloween card is written to find one that passes: no other months, funds, weights, window or twin.
  - Nothing in this card changes after a result. A changed rule is a new card with a new id and its own counted
    trial.
  - H016's idea is then closed by this verdict.
- **If it passes, these steps follow in order:**
  1. An independent clean-room audit of the run. It must reproduce the mean within 10% and the trades within 2%.
  2. The lockbox look (2022-01-03 onward, gates L1 to L3), only on the owner's yes.
  3. The red-team memo.
  4. Shadow, only on the owner's yes, with kill rules from the bootstrap.
- **In shadow, if it ever gets there:** review if the bot trails its coin-flip control for twelve months running.
  That leads to a review, never to a change of rules.

## Choices made in writing this card

- **The family is calendar_behavioural:** H016's family, and the honest home of a calendar rule. A new family would
  lower G9's bar (to about 0.6) without changing the evidence, so it was not used.
- **t_hurdle is 2.0, a replication of a published effect.** It does not enter v2's G2.
- **post_publication_from is 2017-05-01.** It follows the latest out-of-sample test (to April 2017), not the 2002
  original. This is the strictest honest choice: G6 then rests on about four and a half seasons.
- **Benchmarks are SPY and EFA**, the market the funds hold. G8 is reported only.
- **The twin is the lab's standard time-shift twin, not a twin built for this card.** A random-phase twin would have
  more power, but it would be a new test that no gate calibration covers.
- **What the noise test checks.** It uses random-phase chance rules on the real funds to check that this card's shape
  does not pass the gates too easily. It is run after the build and reports only how many chance rules passed, never
  the rule's own result.
- **Effect sizes for the power estimates are the papers' figures, not the lab's.** The model that chose this card
  knows something of how markets moved in 2001-2021. That knowledge was not used to choose, and the scoring was done
  on (a) to (d) as written. This is the lab's standing limit (PROJECT_STATUS, Known limitations): only the lockbox and
  live data are fully clean.

## Amendment 1 (2026-12-13, at the build, before any data run of this card)

The builder and the blind tester read the card apart and reached the same readings. None of them changes the
baseline's positions, window, costs, twins or gates. They are written here so that no one has to reconstruct them.

1. **A window that starts inside the season holds from its first session.** R3's in-season rule applies to every
   session of each run's own window.
   - R2's "nothing is held before the first November session in the window" describes the baseline's window, whose
     first session (2001-08-27) is out of season.
   - So the SPY-only neighbour, scored from 1993-01-29, holds that season's rest through 1993-04-30. The EEM-added
     neighbour, from 2003-04-14, holds through 2003-04-30.
   - The first night of a window has no return in its panel, so the engine sets those weights to zero: 1 for SPY-only
     and 6 for EEM-added. This is research/CONVENTIONS.md's first-session rule, so R5's nonzero count is explained.
   - The baseline has no zeroed weight.
2. **The October-to-April neighbour holds from 2001-10-01**, by its own months. October 2001 is inside the baseline's
   window.
3. **The noise test's twins use seed 3 for every chance rule**, as the counted run's twins do (`runner.twins`), so the
   noise test calibrates exactly the G3 the counted run will use.
4. **G9's family count in the noise test** is every non-lockbox trial in calendar_behavioural, plus 5 (the card's own
   trials at its counted run), as `run_prelock` counts them.
5. **Only a run that records its ledger row writes the official noise file.** `noise_test_h044.json`, the file the
   counted run waits for, comes only from an official run that also records its ledger verdict row. A direct call that
   does not record writes under another name. This closes a gap the builder found.

## Amendment 2 (2026-12-13, after the independent build review, before any data run of this card)

The review (`research/audits/h044-build-review.md`) found no blocker. Four findings are settled here.

1. **G9's bar is higher than this card says, so the honest chance is about 1%, not 3%.**
   - The counted run (`runner.run_prelock`) reads the family's spread of Sharpe ratios after it records the card's own
     five trials, so the five are in that spread.
   - With H011's and H034's recorded Sharpe ratios, the bar is about 0.82 a year if the neighbours fall at 80% to 110%
     of the baseline, and about 1.00 if all five are equal (the review's arithmetic, `tests/test_h044_review.py`).
   - The "about 0.72" written above came from the earlier six trials alone.
   - The rule does not change: G9 is the runner's own, as on every card. Only the expectation does. At the published
     size the strategy's Sharpe ratio is near 0.48, so G9 passes only a few times in a hundred.
   - The noise test's G9 reads the earlier six only, so chance rules pass it more easily than the counted run would.
     The calibration leans conservative.
2. **The noise test keeps only pass or fail for each chance rule.**
   - A chance rule's gate values (its mean, t, p and slices), kept beside its offsets in the report and the saved rule
     files, would let least squares over the 200 rules recover this card's own mean before its counted run. One block
     in seven of every chance rule is the card's own months.
   - Rows and saved files now hold the gate passes only. `h044_noise.judge` gives the full gate rows to tests.
3. **The ledger verdict row is recorded before the noise test's files are written,** so the file the counted run
   waits for never stands without its row.
4. **A builder's test that compared a wall-clock field is fixed.**
