---
id: H040
title: Sell a monthly at-the-money SPY put (modelled from SPY and VIX), but only while SPY is above its ten-month average
family: volatility_risk_premium
status: CARD
novelty: intersection
engine: daily
strategy: trend_guarded_put_write
params:
  series: PUTMODEL_ATM
  signal: SPY
  months: 10
'null': shift
t_hurdle: 3.0
benchmarks:
- PUTMODEL_ATM
post_publication_from: '2013-01-01'
neighbors:
- label: 8-month average
  params:
    months: 8
- label: 12-month average
  params:
    months: 12
- label: strike 5% below SPY (modelled)
  params:
    series: PUTMODEL_OTM5
- label: put spread, ATM sold and 10% below bought (modelled)
  params:
    series: PUTMODEL_SPREAD10
sources:
- research/papers/2026-12-04-options-selling-premium.md (index put-writing WEAKENED; PUT 1986-2015 gross 10.13% a year, volatility 10.16%, skewness -2.09; Bondarenko 2016, 2019, Cboe-funded)
- research/papers/2026-12-11-option-selling-tail-and-cboe-indexes.md (the model's labels: VIX about 1.1-1.2 times ATM volatility; skew 3.1 and 6.7 vol points at 5% and 10% below; 1996-2002 SPX quoted spreads 7.2%, 13.9%, 28.6% of mid; VIX timing CONTESTED; premium WEAKENED after about 2012, Dew-Becker and Giglio 2025)
- research/papers/2026-12-11-trend-following-century-and-long-only.md (long-only moving-average timing: DEAD for return, ALIVE for smaller drawdowns in slow bear markets; Zakamulin)
memory_checked: [O01, O02, H022, H010, H021, H033, H006]
registered: '2026-12-11'
---

## Why this card exists

The owner (2026-12-11, as relayed): "For selling options, you have to model the tail. It's only good if you model
the tail, else you'll get polarized" (most likely "pulverized"), and, in the sprint's own chat, "i want something that
works ... maybe adding more to them or modifying". His two
live cards, O01 and O02, sell naked at-the-money SPY puts. This card tests one way of modelling the tail, built from
two of his ideas: sell puts only while the market's trend is up. The trend scout's note gives trend following, in
long-only form, one live use: smaller drawdowns in slow bear markets (ALIVE), which is where put-writers lose most
(PUT's worst drawdown, about -33%, came in 2007-2009).

## The honest limits, first

- **There is no free history of option prices.** Cboe's strategy indexes are sold through its paid DataShop, and
  Cboe's methodology documents forbid using its index data as input to AI models without written consent (the
  2026-12-11 note, facts 5 and 6). So this card uses a **model**: put prices computed from SPY's real prices and the
  real VIX with the assumptions A1-A9 below. The model's **premium is an assumption**: if the VIX overstates or
  understates what puts really cost, the model's level of return is wrong by about that much.
- **What the model can test fairly is the timing**, because the same assumptions hold in every month: does being out
  in downtrends cut the losses by more than the premium it gives up? G3 (twins) and G8 (alpha against always
  selling the modelled put) ask exactly that. G2's level of return mostly measures assumption A1.
- **Overlap with H022 (rejected).** The guard is H022's ten-month signal, read on SPY. H022 asked whether that signal
  times the five funds themselves (it did not: twins p 0.36). Here it times a different return, the put premium,
  on a different mechanism (put-writing's losses cluster in sustained declines). A reader may call that H022's
  signal on a new asset; so the card takes the higher hurdle (t 3.0, new) and says so.
- **Whatever this card shows, it cannot go live from a backtest.** A put strategy goes live only as a new
  options-bot card, judged forward on real quotes, through a session the owner watches.

## Mechanism

Put sellers are paid the variance risk premium: implied volatility (19.3% on average) above realized (15.1%),
1990-2018 (Bondarenko 2019, in the 12-04 note). The premium's cost is a left tail: losses arrive in crashes and,
above all, in slow bear markets where the put is in the money month after month. Volatility clusters, and declines
come in runs, so a slow filter that is out of the market in sustained declines should miss a larger share of the
losses than of the premium. Who is on the other side: buyers of portfolio insurance, who pay more than the expected
loss, and pay most when protection is most wanted.

## The model (every assumption labelled; all of them are parameters of the series, fixed now)

The series are built by `qlab/research/putmodel.py` from the lab's cached SPY (adjusted and raw closes, dividends),
VIX close and ^IRX, and stored as data-only "funds" PUTMODEL_ATM, PUTMODEL_OTM5 and PUTMODEL_SPREAD10 in the lab's
cache. Each is the value of a $1 account, fully cash-secured, rolling monthly.

- **A1, the at-the-money implied volatility** = VIX close / 1.15 (practitioner rule "VIX is about 1.1 to 1.2 times
  ATM volatility"; two stress days in 2024 gave 1.23 and 1.34).
- **A2, skew** (the multiple of ATM volatility at a strike below the money): 1.18 at 5% below, 1.39 at 10% below
  (the 1985-2001 average of 3.1 and 6.7 vol points over an ATM level of about 17%, so skew as a ratio is held
  fixed; the note says the ratio is roughly flat or falls in crises).
- **A3, prices:** Black-Scholes for a European put on SPY's raw (unadjusted) close, with the volatility from A1-A2,
  the interest rate = ^IRX / 100 (continuous compounding approximation), dividend yield q = 1.8% a year (fixed,
  T0), and time = calendar days to expiry / 365.
- **A4, costs:** every option sold is sold at the model price less half the quoted spread, and every option bought
  is bought at the model price plus half the quoted spread; half-spreads are 3.6% of the price at the money, 6.95% at
  5% below and 14.3% at 10% below (half of SPX's 1996-2002 medians of 7.2%, 13.9% and 28.6%; today's SPY spreads are
  narrower, so this is conservative). Settlement at expiry costs nothing.
- **A5, the roll:** at the close of each standard monthly expiry session (the third Friday, or the session before
  it when that Friday is not a session), the expiring options settle at intrinsic value on SPY's raw close, and the
  account sells the put (and for the spread buys the wing) that expires at the next standard monthly expiry. Strikes
  are exactly SPY's raw close times (1 - moneyness): no strike grid. Held to expiry; no early exercise or assignment
  (SPY options are American and physically settled; ignored).
- **A6, size:** the number of puts at each sale = account value / strike (fully cash-secured at the strike, as O01);
  for the spread the same number of wings is bought (the account stays fully secured at the sold strike, as O01, so
  the spread differs from the naked put only by the wing).
- **A7, cash:** everything not paid out earns ^IRX daily, actual/360 on calendar days, as the lab's engine does.
- **A8, daily value:** cash minus the puts' model value at that day's SPY raw close and VIX close (plus the wings'
  model value for the spread). A day without a VIX or SPY close carries the last value.
- **A9, as a fund:** the series' "open" on each session is the previous session's value, so its whole daily
  change sits in the day segment, and a decision made after a close is in force from the next session's day segment.
  The first value is 1 on the first roll session on or after SPY's first session (1993-01-29); the series is never
  traded by anything but cards that name it.

## Prediction

Holding the modelled put-write only in cycles that begin while SPY is above its ten-month average earns more, after
costs and over T-bills, than holding it for the same number of cycles at random times (G3), and more than its stake
in always selling explains (G8, alpha t at least 2 against PUTMODEL_ATM).

## Rules

- **Decision, once a cycle:** after the close of the session **before** each roll session (so the decision never
  uses the roll session's own close), compare SPY's adjusted close on that session with the mean of SPY's adjusted
  closes on the last `months` month-end sessions up to and including it (fewer than `months` month-ends: off). Above
  the mean: on for the cycle that starts at the roll session's close. Otherwise off.
- **Holding:** on = 100% of capital in the named series for the whole cycle (from the roll session's close to the
  next roll session's close); off = T-bills. In segments (A9): an on decision for the cycle starting at the close of
  roll session r puts the weight in day[r+1] through day[r'] (r' the next roll session) and in the night segments
  between, which carry no return by construction.
- No other rule. The guard reads SPY only; the put series is never used to decide.

## Coin-flip twin

The generic one: the same on-and-off pattern of cycles shifted in time (2,000 twins). It asks whether the cycles
that begin in an uptrend pay more than other cycles.

## Neighbours (four, declared now)

1. An 8-month average. 2. A 12-month average. 3. The put sold 5% below SPY (PUTMODEL_OTM5). 4. The put spread:
the ATM put sold and the 10% below put bought (PUTMODEL_SPREAD10), the guard unchanged.

Neighbours 3 and 4 also show, under the model's labels, what a lower strike and a bought wing cost and save.

## Expected activity (no returns looked at)

About 12 cycles a year from 1993 to 2021 (about 345 cycles), on in perhaps two-thirds of them; switches happen when
SPY crosses its average at a roll, a few times a year at most.

## Costs, capacity

- The model's option costs (A4) are inside the series; the lab's 1.5 bp a side applies when the strategy switches
  the series on or off. G4 doubles only the lab's cost, not A4: a limitation, recorded.
- Capacity: one SPY put per $70,000 or so; not binding for the lab.

## Competing explanations

- **The model itself:** if VIX / 1.15 overstates the real price of puts in calm uptrends more than in downtrends,
  the guard would look better than it is. The live options bot's quotes are the only check.
- **Beta:** a put-writer's beta to SPY is about 0.5; being out in downtrends removes market exposure in falling
  markets. G8 against the always-on series separates timing from that only partly (both carry the same beta when
  on).

## Why it may fail

- Trend filters whipsaw: a V-shaped fall and rebound (1998, 2020) puts the guard out after the loss and keeps it
  out for the recovery, when premiums are richest.
- The 2010s were full of trend reversals (the trend scout's note).
- The variance premium in traded puts shrank after about 2012 (Dew-Becker and Giglio).

## Tombstone

A backtest here can only earn a new options-bot card judged forward on real quotes. If that card is ever written,
its own kill rules apply.
