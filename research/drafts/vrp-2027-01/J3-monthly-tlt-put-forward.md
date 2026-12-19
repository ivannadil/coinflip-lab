---
id: J3
title: Sell a one-month at-the-money TLT put at 15:45 on each monthly expiry session, fully cash-secured as O01, against a control that holds its delta in TLT
family: volatility_risk_premium
status: DRAFT
novelty: transplant
engine: options
strategy: cash_secured_put_roll
params:
  underlying: TLT
  moneyness: 0.0
  expiry: next_monthly
  sale_sessions: monthly_expiry
  decision_before_close_min: 15
  capital: 100000
  feed: indicative
'null': custom
t_hurdle: 3.0
checkpoint_sessions: 252
checkpoints_max: 10
checkpoint_t: 2.84
benchmarks:
- TLT
neighbors:
- label: strike 2% below TLT's price
  params:
    moneyness: 0.02
- label: strike 5% below TLT's price
  params:
    moneyness: 0.05
- label: the weekly calendar (O01's)
  params:
    expiry: next_week_last
    sale_sessions: week_last
- label: IEF instead of TLT (7-10 year Treasuries, the same mechanism on a shorter bond)
  params:
    underlying: IEF
sources:
- "Choi, Mueller and Vedolin (2017, Review of Finance 21(3)): shorting Treasury variance swaps (replicated from Treasury futures options) had an annual Sharpe of almost two, not explained by standard risk factors, and stayed highly significant after transaction costs and margin (research/papers/2026-12-19-option-premium-underlyings-calls-vix-futures.md, section 1c)"
- "Heston and Todorov (working paper): 2006-2020, most of 20 futures markets, bonds among them, had significant variance premia while the S&P 500's was not significant (same note, section 1b; parts UNVERIFIED)"
- "Sabtchevsky, Whelan, Vedolin and Mueller (2017, SED paper): relative to their volatility, Treasury premia are comparable to equity premia (same note, section 1c)"
memory_checked: [O01, O02, O03, H040, H007]
drafted: '2026-12-19'
registered: not registered (a draft for January; an O number is given only at registration, on the owner's yes)
---

## Status, first

**A draft for January, forward-only, like O01.** The lab has no TLT option prices, so nothing can be backtested
tonight. **The power check tool does not handle options cards** (it knows fund and stock cards only), so its power
below is the lab's own arithmetic, stated with its assumption. Building it means adding TLT to the options bot and a
session the owner watches, both on his yes.

## Why this draft exists

The newest cross-asset evidence says the option premium is **more reliable outside the S&P 500**: in 2006-2020 most
of 20 futures markets carried a significant variance premium and the S&P 500 did not (Heston and Todorov). Treasuries
have the strongest published number that survives costs: shorting Treasury variance had a Sharpe of almost two after
costs and margin (Choi, Mueller and Vedolin). The lab's options bot sells only SPY puts. TLT options are among the most
traded ETF options and settle in shares like SPY's, so O01's whole machinery carries over.

## Mechanism (as the sources give it)

Holders of long Treasuries buy protection against rate spikes; dealers who sell it are paid for risk they cannot
hedge away, and the premium rises with uncertainty about inflation and rates (Choi, Mueller and Vedolin; Sabtchevsky
et al.). A put seller stands where the dealer stands.

## The tail, first

A TLT put seller loses when long rates jump. Before 2022 TLT's worst months were -13.1% (January 2009), -10.0% (July
2003) and -8.2% (November 2016), and its worst day -6.7% (17 March 2020); its yearly volatility was 13.9% (the lab's
cached prices, read to 2021 only). The control holds the put's delta in TLT, so the lead loses only what a
delta-matched holder would not, but in a jump that is the whole gamma loss.

## Rules

O01's rules word for word, with three changes: the underlying is TLT; the put is sold at 15:45 on each standard
monthly expiry session and expires at the next (PUT's calendar, O01's neighbour 3); and a $100,000 book holds as many
contracts as its cash secures at the strike (a TLT contract needs about $9,000 to $10,000). Fees, fills at the bid and
the ask, the fail-closed list, the self-check and the fill check are O01's.

## The control (O01's)

TLT shares equal to the put's Black-Scholes delta x 100 x contracts, re-set at every decision, the rest in T-bills,
paying half a cent a share. TLT's monthly dividends are credited on ex-dates. The lead is the book's cycle return minus
the control's.

## Power (the lab's arithmetic; the tool cannot check options cards)

- **Noise.** A monthly at-the-money put against a control re-set to its delta every session had a lead noise of 2.15%
  a year on SPY (the lab's put model, 1993-2021). On TLT, with the fund's own past volatility x 1.10 standing in for
  its implied volatility, the figure was 2.39%. The same stand-in overstated SPY's noise by about half (3.36% against
  2.15%), so TLT's is probably about **1.5% to 2.4%** a year.
- **Premium.** No study sizes the premium on TLT options themselves. The draft takes Choi, Mueller and Vedolin's
  Sharpe of almost two for short Treasury variance and **assumes a delta-hedged at-the-money put earns half of it**
  (an information ratio of 1.0), because a single option's hedged result is a noisier slice of the same variance bet.
  That is the card writer's conversion, not a lab result.
- **The chance of proof** (t of 2.84 at a checkpoint, ten looks): at an information ratio of 1.0, about **63%** by the
  tenth year (t grows as the ratio x the square root of the years); at 0.75, about 32%; at 0.5, about 10%. So it passes
  the 50% line only if the conversion holds. It is fragile, and says so.
- For comparison, the same arithmetic gives O01 (weekly, SPY) 29% and O02 (one-session) about 1% by year ten at PUT's
  long-run 2.4% a year.

## A faster way to the same answer (needs a purchase)

Real end-of-day TLT and SPY option history would let the lab test this rule on 2007-2021 in weeks instead of ten
years: on the arithmetic above, about 80% power over 15 years at an information ratio of 1.0. It needs a data purchase
(for example ORATS from 2007, $99 a month plus $599 for history, or historicaloptiondata.com from 2002, full history
from $1,150; prices from the vendors' pages, 12-19 note) and an options backtester the lab does not have yet. Both are
the owner's decisions; licence terms differ by vendor (one bars use for training AI models; Cboe asks for a signed
licence).

## Costs

TLT options are quoted in pennies near the money; the bot measures the real spread from its first cycle, as it does
for O01 (O01's median cost so far is 0.009% of the book a cycle). Assignment of a deep in-the-money put before expiry
is rational when the interest on the strike exceeds the put's remaining time value; the bot counts it.

## Why it may fail

- The Sharpe of almost two is for variance swaps on Treasury futures over a sample that may end in 2010; TLT options,
  the hedged single put and the years since may pay much less.
- Rate spikes cluster with policy surprises (the 2013 taper tantrum; 2022, which the lab has not read).
- No published record of a TLT put-writing strategy was found (Cboe's PTLT index exists, with no figures seen).

## Data seen before this draft

TLT's worst months and days before 2022 (above), and the noise of a modelled TLT put against its delta control. No
return of this rule on real option prices exists or was looked at.
