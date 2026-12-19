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
- label: the second future against the VIX instead of the front one
  params:
    contract: second
- label: the curve read from the three-month VIX index (VIX3M above VIX) instead of the front future
  params:
    signal: VIX3M_OVER_VIX
- label: a quarter-size short
  params:
    size: 0.25
sources:
- "Cheng, via CXO (30 Sep 2014): selling the nearest VIX future when futures/spot is above one, cash otherwise, monthly, made 4.3% a month over cash, March 2004 to July 2014, gross; Quantpedia lists the same idea with a Sharpe of 0.36 (unit not stated) (research/papers/2026-12-19-option-premium-underlyings-calls-vix-futures.md, section 6a)"
- "Hu and Jacobs (2026, JFQA 61(7)): a 1-month VIX future held to expiry lost the buyer 3.7% a month, annual Sharpe -0.405, March 2004 to November 2022, gross; terciles of their own real-time model of expected VIX futures returns were 11 points a month apart, t 3.04, with the model's predictive slope falling from 0.44 to 0.13 over the sample (same note, sections 3a and 6a)"
- "Simon and Campasano (2014, J. Derivatives): a hedged basis rule made 53% a year, 2006-2011, with costs; a later out-of-sample check was slightly negative (Quantpedia). Eraker and Wu (2017, JFE): the 1-month constant-maturity long lost about 30% a year, 2006-2013. Verdicts: the premium WEAKENED, its timing CONTESTED (same note, sections 3 and 6)"
memory_checked: [H040, H033, O01, O02, O03]
drafted: '2026-12-19'
registered: not registered (a draft; an H number is given only at registration, on the owner's yes)
---

## Status, first

**A draft that, on published numbers, looks well below the 50% line, so the research does not recommend spending a
download on it.** The lab holds no VIX futures prices, so the series it names (`VIXSHORT_HALF`) does not exist, its
rule is not coded, and the power check (`qlab power`) cannot run. If the owner wants the check anyway, it is the first
step after the data; below 50% the draft joins J2 in the refused list. The reasons are under "Power".

## Why this draft exists

VIX futures carry the S&P 500's volatility premium in a different instrument, with real traded prices (not the put
model's assumed premium), and the lab has never traded or tested them. It is the same market's premium, not a new
one: the S&P 500's option premium has weakened since about 2012 (Dew-Becker and Giglio; Heston and Todorov find it not
significant in 2006-2020).

## Mechanism (as the sources give it)

- Buyers of VIX futures pay for insurance against volatility spikes, which come with market falls; sellers are paid
  for carrying that risk (Eraker and Wu 2017; Cheng 2019, hedging demand).
- The seller does best when the futures curve slopes up (futures above the VIX, "contango") and earns the roll-down;
  after a spike, when futures sit below the VIX, expected short returns fall and can turn negative (Cheng; Simon and
  Campasano; Hu and Jacobs).

## The tail, first

- On 5 February 2018 the front VIX future rose **112.6%** in one session (15.625 to 33.225), and the 30-day blend
  that short-VIX funds track rose **96.1%**. A full-size short of the blend lost 96.1% of its collateral in a day; a
  short of the front contract alone lost more than all of it.
- XIV (-1x) was wound up; SVXY fell 83% the next session and has been -0.5x since 27 February 2018. That is why this
  draft holds half size: a 96% day would cost about 48%.
- SVXY's own record, net of its 0.95% fee: +11.7% a year since October 2011, but **-4.4% a year over the 10 years to
  November 2026** (ProShares).

## Rules (to be coded only after the data exist)

- **The series** `VIXSHORT_HALF`: a $1 account short half its value in the 1-month constant-maturity blend of the first
  two VIX futures (S&P's short-term VIX futures index method), re-set every session, the rest in T-bills. Built from
  daily futures settlements; a data-only series like the `PUTMODEL_*` series.
- **Decision, every session:** after the close, the front future's settlement divided by the VIX close. Above
  `ratio_min` (1.0): on for the next session; otherwise T-bills. Strict timing.
- Nothing else. The series' own returns are never used to decide.

## Coin-flip twin

The generic shift (2,000 twins): the same on-and-off pattern shifted in time. It asks whether contango days pay the
short more than other days, which is the published claim.

## Power (a reading of published numbers; the tool cannot run without the data)

- **G9 is the gate that decides.** Over about 16 years (2006-2021), G9's bar for a new card in this family is a Sharpe
  ratio of **0.80** a year for normal returns (the lab's `failures.g9_bar`: the family's 5 trials plus this card's 5;
  1.02 over 10 years, about 1.07 over 9). The G9 test also charges for skew and fat tails, which short-VIX returns have
  in the extreme, so the real bar is higher.
- **The published Sharpe ratios are far below it.** Always selling earned about **0.4** before costs, 2004-2022 (Hu
  and Jacobs). The timed rule itself is listed at **0.36** (Quantpedia, unit not stated). At a true Sharpe of 0.4,
  G9 passes about 5% of the time over 16 years, before the tail charge.
- The large timing numbers (t 3.04) belong to Hu and Jacobs' own forecasting model, not to this futures-above-VIX
  rule, and that model's strength fell over their sample. The one out-of-sample check of the basis rule was slightly
  negative.
- **So: well below the 50% line on published numbers.** Only the check, on real data, could say otherwise.

## Data it would need (each needs the owner's yes)

- **Cboe Futures Exchange VIX futures settlements.** The scout saw free daily files for 2013 on; an archive page is
  titled "2004 - 2013", but only 2013 links were visible. With 2013-2021 alone, G1's ten years fail. **Terms:** Cboe's
  website allows one personal, non-commercial copy and asks for a signed licence for other use of its data. A separate
  notice in Cboe's index methodology documents bars use as input to AI models without written consent; whether it
  covers these files is not known (12-11 and 12-19 notes). The lab's VIX file already comes from Cboe's site, so the
  same question applies to it. Not legal advice.
- Or SVXY's and VIX3M's daily history from the lab's usual price source (2011-2021, SVXY's -1x years halved), which
  only just meets G1's ten years.
- Nothing from 2022 on would be read before the lockbox.

## Costs

Rolling the blend costs a spread on two futures every session; a live version would hold SVXY (0.95% a year) in the
fund bots, on paper.

## Why it may fail

- SVXY's 10-year record is negative, net of fees, and short-VIX funds trade against each other's end-of-day
  rebalancing (BIS; Bank Underground).
- A single day can cost about half the account even at half size.

## Data seen before this draft

The 12-19 literature note quotes the futures settlements of 2 and 5 February 2018 and the VIX close of 2 February.
They show the front future below the VIX at the close of 2 February, so this rule would have been out of the market on
5 February, a day on which most shifted twins would be holding the short. That one known day could carry much of the
twin test. The rule is Cheng's published one, not chosen for that day, but a reviewer must weigh it.
