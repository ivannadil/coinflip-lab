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

**A draft, forward-only like O01, and the only one of the three that might pass, on a generous assumption.** The lab
has no TLT option prices, so nothing can be backtested. **The power check tool does not handle options cards** (it
knows fund and stock cards only), so its power below is the lab's own arithmetic, stated with its assumption. The
lab's rules (CLAUDE.md, loop v2) ask for `qlab power` at 50% or more before any new card is registered, so this draft
**cannot be registered as written**: it needs either a power check for options cards (a build) or the owner's explicit
exception. Running it also needs TLT added to the options bot and a session the owner watches.

## Why this draft exists

The newest cross-asset evidence says the option premium is **more reliable outside the S&P 500**: in 2006-2020 most
of 20 futures markets carried a significant variance premium and the S&P 500 did not (Heston and Todorov). Treasuries
have the strongest published number that survives costs: shorting Treasury variance had a Sharpe of almost two, still
highly significant after costs and margin (Choi, Mueller and Vedolin; read from the abstract, sample not seen). The lab's options bot sells only SPY puts. TLT options are among the most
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
contracts as its cash secures at the strike (a contract needs the strike x 100 in cash). Fees, fills at the bid and
the ask, the fail-closed list, the self-check and the fill check are O01's.

## The control (O01's)

TLT shares equal to the put's Black-Scholes delta x 100 x contracts, re-set at every decision, the rest in T-bills,
paying half a cent a share. TLT's monthly dividends are credited on ex-dates. The lead is the book's cycle return minus
the control's.

## Power (the lab's arithmetic; the tool cannot check options cards)

- **Noise.** A monthly at-the-money put against a control re-set to its delta every session had a lead noise of 2.15%
  a year on SPY (the lab's put model, 1993-2021). On TLT, with the fund's own past volatility x 1.10 standing in for
  its implied volatility, the figure was 2.39%. The same stand-in overstated SPY's noise by about half (3.36% against
  2.15%), so if the model's noise is right, TLT's is somewhere between **1.5% and 2.4%** a year. The 63% below does
  not depend on it, because it assumes the ratio of premium to noise directly.
- **Premium.** No study sizes the premium on TLT options themselves. The draft takes Choi, Mueller and Vedolin's
  Sharpe of almost two for short Treasury variance and **assumes a delta-hedged at-the-money put earns half of it**
  (an information ratio of 1.0), because a single option's hedged result is a noisier slice of the same variance bet.
  That is the card writer's conversion, not a lab result. Two checks on it: the lab's model gives SPY's hedged monthly
  put a ratio of about 0.88 over 1993-2021 (1.90% against 2.15%, the model's assumed premium, when the S&P premium was
  large); and an unverified excerpt puts short fixed-income volatility at a Sharpe of about 0.5 (Fallon, Park and Yu
  by asset class), half of which (0.25) would give about 2%.
- **The chance of proof** (t of 2.84, looked at once in year ten; t grows as the ratio x the square root of the
  years): at an information ratio of 1.0, about **63%**; at 0.75, about 32%; at 0.5, about 10%. Counting all ten yearly
  checkpoints raises these a little (about 70%, 41% and 17%). It passes the 50% line only if the conversion holds. It
  is fragile, and says so.
- For comparison, at PUT's long-run alpha (2.4% a year, 1986-2018, before costs) and one look in year ten, the same
  arithmetic gives O01 (weekly, SPY, t 2.84) 29% and O02 (one session, t 3.64, its own card's bar) about 1%; net of
  their measured costs, about 15% and well under 1%.

## A faster way to the same answer (needs a purchase)

Real end-of-day TLT and SPY option history would let the lab test this rule on 2007-2021 in weeks instead of ten
years: about 80% over 15 years at an information ratio of 1.0, counting only the t bar (G1, G3 and G9 would still
apply to a backtest card). It needs a data purchase
(for example ORATS from 2007, $99 a month plus $599 for history, or historicaloptiondata.com from 2002, full history
from $1,150; prices from the vendors' pages, 12-19 note) and an options backtester the lab does not have yet. Both are
the owner's decisions; licence terms differ by vendor (one bars use for training AI models; Cboe asks for a signed
licence).

## Costs

TLT options are quoted in pennies near the money; the bot measures the real spread from its first cycle, as it does
for O01 (O01's median cost so far is 0.009% of the book a cycle). Assignment of a deep in-the-money put before expiry
is rational when the interest on the strike exceeds the put's remaining time value; the bot counts it.

## Why it may fail

- The Sharpe of almost two is for variance swaps on Treasury futures, from an abstract, over a sample that may end in
  2010; TLT options,
  the hedged single put and the years since may pay much less.
- Rate spikes cluster with policy surprises (the 2013 taper tantrum; 2022, which the lab has not read).
- No published record of a TLT put-writing strategy was found (Cboe's PTLT index exists, with no figures seen).

## Data seen before this draft

TLT's worst months and days before 2022 (above), and the noise of a modelled TLT put against its delta control. No
return of this rule on real option prices exists or was looked at.
