---
id: H008
title: Buy SPY after a sharp three-day fall and hold three sessions
family: liquidity_provision
status: CARD
novelty: transplant
strategy: dip_buy
params:
  symbol: SPY
  lookback: 3
  z: 1.5
  hold: 3
'null': shift
t_hurdle: 3.0
registered: '2026-11-21'
neighbors:
- label: only when VIX >= 20
  params:
    vix_min: 20
- label: z = 2.0
  params:
    z: 2.0
- label: 5-day fall
  params:
    lookback: 5
- label: QQQ
  params:
    symbol: QQQ
prior_trials: 1
sources:
- Nagel (2012), RFS 25(7)
- Dai, Medhat, Novy-Marx & Rizova (2023)
---

## Mechanism
Buying what has just been sold hard supplies liquidity to sellers in a hurry. Nagel (2012) shows the return
to doing this rises when intermediaries are stretched, which shows up as a high VIX.

## Prediction
After SPY falls by more than 1.5 times its usual three-day move, the next three sessions earn more than an
average three-session window, and more still when VIX is at or above 20.

## Rules
At the close, if the three-day return is below -1.5 x (63-day daily volatility x sqrt(3)), buy the next
opening auction and sell at the close three sessions later. Uses only completed closes, so it is strict.

## Why it may fail
"Buy the dip" is one of the most popular retail rules. Nagel tested stocks and industries, not an index
fund, so this is a transplant. It buys into crashes: the losses arrive together and are large.

## Tombstone
Kill rules from the bootstrap; review after any single trade losing more than 8%.

**Disclosure.** While checking that the engine ran, I ran this exact rule once on pre-lockbox data before this card was written, and saw its result. The parameters here are the ones used in that run, unchanged. The run is counted as a trial (`prior_trials: 1`).
