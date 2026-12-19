---
id: J2
title: Sell the monthly at-the-money SPY put (modelled from SPY and VIX) only in cycles that begin while VIX is above its one-year median
family: volatility_risk_premium
status: DRAFT
novelty: intersection
engine: daily
strategy: vix_high_put_write
params:
  series: PUTMODEL_ATM
  window: 252
'null': shift
t_hurdle: 3.0
gates: v2
benchmarks:
- PUTMODEL_ATM
post_publication_from: '2019-01-01'
neighbors:
- label: half-year median
  params:
    window: 126
- label: two-year median
  params:
    window: 504
- label: strike 5% below SPY (modelled)
  params:
    series: PUTMODEL_OTM5
- label: put spread, ATM sold and 10% below bought (modelled)
  params:
    series: PUTMODEL_SPREAD10
sources:
- "research/papers/2026-12-11-option-selling-tail-and-cboe-indexes.md, fact 12 and section 5 (Bondarenko 2019 via Cboe: PUT's raw monthly return about 0.6% when VIX starts the month in its lowest fifth and about 1.1% in its highest, 1990-2018, gross, read from a chart, no test statistic; the worst months are in the top fifth too. CONTESTED)"
- "research/papers/2026-12-11-option-selling-tail-and-cboe-indexes.md, section 5 (Bekaert and Hoerova 2014, J. Econometrics: the variance premium is larger in variance points when VIX is high; Andersen, Fusari and Todorov 2015, JFE: premia stay high after crises while risk fades. Against: Cheng 2019, RFS: the premium falls or stays flat when risk rises)"
memory_checked: [H040, H006, H022, O01, O02, O03]
drafted: '2026-12-19'
registered: not registered (a draft for January; an H number is given only at registration, on the owner's yes)
power:
  checked_on: '2026-12-19'
  sims: 200
  p_all: 0.11
  verdict: not_judgeable
  edge_annual: 0.007
  source: "Bondarenko 2019 via Cboe (research/papers/2026-12-11-option-selling-tail-and-cboe-indexes.md, section 3.1): PUT's mean monthly return by VIX fifth at the start of the month, about 0.61, 0.67, 0.79, 0.78 and 1.11%, 1990-2018, gross; a rule on in the top two fifths (0.945%) against random months (0.792%) gains about 0.15% a month in about 4.6 on-months a year, about 0.7% a year"
---

## Status, first

**A draft, not a card, and refused.** It is not in `research/hypotheses/` and not in the ledger, and no return of its
rule has been computed. Its rule exists in code (`qlab/strategies/vrp_drafts.py`, no bot uses it) so that
the power check could run it on made-up prices, as loop v2 asks before any card.

- **G1 fails on the real data, at any edge.** G1 counts runs of holding, not switches. On the real VIX before 2022 the
  rule holds the series in **48 separate runs** (95 switches) in 29 years, under G1's 60. The power check keeps VIX
  real, so every simulation shows the same 48. This is the lab's own lesson from H040 ("count runs from positions
  before carding a regime rule"), which this draft should have applied before it was written; the check caught it.
- **And the chance of passing G2, G3 and G9 together is 11%** at the published reading of 0.7% a year over the twins
  (2026-12-19; 200 simulations, seed 0; the family's 5 trials in the ledger plus this draft's 5): G3 16%, G9 18%.

**Not judgeable, and no edge would change it.** It is recorded in `research/memory/not-judgeable.yaml` (entry 3,
after the 12-19 sprint's two; on committed code 7307014, which is 3d8faf6 after the rebase), never in the ledger. An
earlier run that night used an even-spacing reading of 0.9% a year (p_all 0.13) on uncommitted code; it was replaced
by this one before anything was merged.

## Why this draft exists

The overnight research of 2026-12-19 asked what the lab could test about the option premium **today, with data it
already holds**. The only option prices the lab has before 2022 are the model's (`PUTMODEL_*`, built from SPY and the
VIX), and the model fixes the premium's level by assumption (A1: at-the-money volatility = VIX / 1.15). A fair
question for the model is therefore a **timing** question, where the same assumption holds in every month. H040 asked
it with SPY's trend and was rejected (no better than its twins, p 0.29). The one timing variable with a published
size for put-writing is VIX itself.

## Mechanism (as the sources give it)

- The variance premium is bigger in dollars, and in variance points, when VIX is high (Bekaert and Hoerova 2014).
  After crises, premia stay high while the risk itself fades (Andersen, Fusari and Todorov 2015).
- PUT's raw monthly return rose from about 0.6% to about 1.1% from the lowest to the highest fifth of VIX at the
  start of the month (Bondarenko 2019, 1990-2018, gross, read from a chart).
- Against it: the premium falls or stays flat as risk rises, and falling premiums come before higher risk (Cheng
  2019). The worst months sit in the top VIX fifth too, so a higher mean may come with a worse tail.

## The model's bias for this rule

VIX is built from out-of-the-money puts as well as at-the-money ones, so VIX / ATM volatility is higher when the skew
is steep, which tends to be in calm, low-VIX markets. A fixed 1.15 therefore overstates the model's premium most in
calm months, the months this rule leaves out. If anything, that biases the test **against** the rule.

## Rules

- **Decision, once a cycle:** after the close of the session before each standard monthly roll session (third
  Friday, or the session before it), compare VIX's close with the median of VIX's closes over the last `window`
  sessions up to and including it. Strictly above: on for the cycle that starts at the roll session's close.
  Otherwise off.
- **Holding:** on = 100% in the named modelled series for the whole cycle; off = T-bills (strict timing, as H040).
- Nothing else. The put series is never used to decide.

## Coin-flip twin

The generic shift (2,000 twins): the same on-and-off pattern of cycles shifted in time. It asks whether high-VIX
cycles pay more than other cycles.

## Expected activity (from VIX alone; no return looked at)

From 1993-02-19 to 2021-12-31: on in 38% of sessions, in 48 separate runs (95 switches). G1 needs 60 runs: it fails.

## Costs

The model's own option costs are inside the series (A4). The lab's 1.5 bp a side applies to each switch: about 3
switches a year, which is negligible.

## The edge put into the power check, and where it comes from

Bondarenko's chart, as the 12-11 note reads it, gives PUT's mean monthly return by the VIX fifth at the start of the
month: about 0.61, 0.67, 0.79, 0.78 and 1.11%, 0.79% on average. A rule on in about the top two fifths earns about
0.945% in its months; twins on in as many random months earn 0.79%. That is about 0.15% a month over about 4.6
on-months a year: **about 0.7% a year over the twins, gross**. It is a reading of a chart, not a measured number.

## Why it may fail

- The top VIX fifth also holds the worst months (Bondarenko), so the higher mean comes with a fatter tail.
- The premium lags rising risk (Cheng): a high VIX that is still rising is the worst time to sell.
- Trailing medians lag: after a long calm spell, a modest VIX rise turns the rule on just before a crash.

## Tombstone

A backtest here could only earn a new options-bot card judged forward on real quotes. The power check says the
lab's data cannot tell this rule from luck at its published size, so under loop v2 it is not run.

## Data seen before this draft

On 2026-12-19 the always-on modelled series were described for the overnight report, before 2022 only (yearly return,
beta, worst months and days). No rule was applied to them and no timing was looked at.
