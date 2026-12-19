---
id: J1
title: Hold a half-size short of one-month VIX futures (SVXY's design since 2018), fully collateralised in T-bills, only while the front future is above the VIX; T-bills otherwise
family: volatility_risk_premium
status: DRAFT
novelty: new
engine: daily
strategy: "vix_futures_contango_short (not coded: it needs data the lab does not hold)"
params:
  series: VIXSHORT_HALF
  ratio_min: 1.0
'null': shift
t_hurdle: 3.0
gates: v2
benchmarks:
- VIXSHORT_HALF
neighbors:
- label: front future at least 5% above the VIX
  params:
    ratio_min: 1.05
- label: front future above the VIX at all (any premium), read on the second future
  params:
    contract: second
- label: the curve read from the three-month VIX index (VIX3M above VIX) instead of the front future
  params:
    signal: VIX3M_OVER_VIX
- label: a quarter-size short
  params:
    size: 0.25
sources:
- "Cheng (2019, RFS 32(1); preliminary paper via Quantpedia): selling VIX futures when the futures-to-spot ratio is above one, cash otherwise, made 4.3% a month, 2004-2014, gross (research/papers/2026-12-19-option-premium-underlyings-calls-vix-futures.md, fact 9)"
- "Hu and Jacobs (2026, JFQA 61(7)): a 1-month VIX future held to expiry lost the buyer 3.7% a month, annual Sharpe -0.405, March 2004 to November 2022, gross; real-time expected-return terciles 11 points a month apart, t 3.04 (same note, facts 6 and 9)"
- "Simon and Campasano (2014, J. Derivatives): a hedged basis rule made 53% a year, 2006-2011, with costs; a later out-of-sample check was slightly negative (Quantpedia). Eraker and Wu (2017, JFE): the 1-month constant-maturity long lost about 30% a year, 2006-2013 (same note, section 3)"
memory_checked: [H040, H033, O01, O02, O03]
drafted: '2026-12-19'
registered: not registered (a draft for January; an H number is given only at registration, on the owner's yes)
---

## Status, first

**A draft for January that cannot be checked tonight.** The lab holds no VIX futures prices, so the series this card
names (`VIXSHORT_HALF`) does not exist yet, its rule is not coded, and **its power check has not run**. The power
check (`qlab power`) is the first step after the owner says yes to the data; if it gives less than 50%, this draft
joins J2 in `research/memory/not-judgeable.yaml` and is never run. Read on published numbers alone, it sits near
that line (section "Power").

## Why this draft exists

The S&P 500's option premium has been weak since about 2012 (Dew-Becker and Giglio; Heston and Todorov find it not
significant in 2006-2020), and the lab's model agrees (its monthly put earned about 0.1% a year over a market-matched
mix before 2022). VIX futures carry **the same premium in a different instrument**, with real traded prices from 2004,
so a test of them does not lean on the put model's assumed premium. The lab has never traded or tested VIX futures.

## Mechanism (as the sources give it)

- Buyers of VIX futures pay for insurance against volatility spikes, which come with market falls; sellers are paid
  for carrying that risk (Eraker and Wu 2017, an equilibrium explanation; Cheng 2019, hedging demand).
- The premium is largest when the futures curve slopes up (contango) and the seller earns the roll-down; in
  backwardation, after a spike, expected short returns fall and can turn negative (Cheng 2019; Simon and Campasano
  2014; Hu and Jacobs 2026). Cheng's own account: his estimate of expected short profits turned negative at the end of
  January 2018, before the February crash.

## The tail, first

- On 5 February 2018 the front VIX future rose **112.6%** in one session (15.625 to 33.225) and the 30-day blend that
  short-VIX funds track rose **96.1%**. A short holding T-bills equal to its full value lost more than all of it.
  "Fully collateralised" does not cap a short future's loss the way it caps a cash-secured put's.
- XIV (-1x) was wound up; SVXY fell 83% the next session and has been -0.5x since 27 February 2018. **That is why
  this draft holds a half-size short**: a 96% day would cost about 48%, not everything.
- SVXY's own record, net of its 0.95% fee: +11.7% a year since October 2011, but **-4.4% a year over the 10 years to
  November 2026** (ProShares).

## Rules (to be coded only after the data exist)

- **The series** `VIXSHORT_HALF`: a $1 account short half its value in the 1-month constant-maturity blend of the first
  two VIX futures (S&P's short-term VIX futures index method), re-set every session, the rest in T-bills. Built from
  the Cboe Futures Exchange's daily settlement prices; a data-only series like the `PUTMODEL_*` series.
- **Decision, every session:** after the close, the front future's settlement divided by the VIX close. Above
  `ratio_min` (1.0): on for the next session; otherwise T-bills. Strict timing (decided after a close, traded at the
  next opening auction).
- Nothing else. The series' own returns are never used to decide.

## Coin-flip twin

The generic shift (2,000 twins): the same on-and-off pattern shifted in time. It asks whether contango days pay the
short more than other days, which is the published claim.

## Power

Not computed: the tool runs a card's own rule on made-up prices drawn from the lab's cached data, and these prices are
not cached. On published numbers only (a rough reading, not a check):
- **G9** is the hard gate. Over the likely window (2006-2021, about 16 years) G9's bar for a new card in this family is
  a Sharpe ratio of **0.80** a year (the lab's own `failures.g9_bar`, the family's 5 trials plus this card's 5; 1.02
  over 10 years). Always holding the short earned a Sharpe of about **0.4** before costs, 2004-2022 (Hu and Jacobs).
  The timing would have to about double that after costs.
- **G3** looks easier: the published timing gaps are large (terciles 11 points a month apart, t 3.04).
- So the draft sits near the 50% line, and the check decides.

## Data it needs (each needs the owner's yes)

- **Cboe Futures Exchange VIX futures settlements**, March 2004 on (free on Cboe's site). **Terms flag:** Cboe's site
  allows one personal, non-commercial copy and asks for a signed licence for any use of Cboe data, and its methodology
  documents bar use as input to AI models without written consent (12-11 and 12-19 notes). The lab's VIX file already
  comes from Cboe, so the same question applies to it. Not legal advice: the owner decides.
- Or, for a shorter test (2011-2021), SVXY's and VIX3M's daily history from the lab's usual price source, with SVXY's
  -1x years halved. G1 needs 10 years, which this only just meets.
- Nothing from 2022 on is read before the lockbox.

## Costs

Rolling the blend costs a spread on two futures every session; the lab would apply its cost model plus a futures
spread to be stated before any run. A live version would hold SVXY (0.95% a year) in the fund bots, on paper.

## Why it may fail

- The one out-of-sample check of the basis rule was slightly negative (Quantpedia, on Simon and Campasano).
- SVXY's 10-year record is negative, net of fees, and short-VIX funds now trade against each other's end-of-day
  rebalancing (BIS; Bank Underground).
- A single day can cost about half the account even at half size; kill rules would have to be written for that.

## Data seen before this draft

The 12-19 literature note quotes the futures settlements of 2 and 5 February 2018 and the VIX close of 2 February.
They show the front future below the VIX at the close of 2 February, so this rule would have been out of the market on
5 February. That was read before the draft. The rule is Cheng's published one (futures above spot), not chosen for it,
and the twin test compares it with shifted copies of itself, so the single day decides nothing alone. It is
disclosed here so a reviewer can judge.
