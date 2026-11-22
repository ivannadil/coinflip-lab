---
id: H001
title: Hold SPY overnight only (close to next open)
family: overnight_risk_transfer
status: CARD
novelty: replication
strategy: overnight_hold
params:
  symbol: SPY
'null': paired_night_day
t_hurdle: 2.0
registered: '2026-11-21'
neighbors:
- label: QQQ
  params:
    symbol: QQQ
- label: IWM
  params:
    symbol: IWM
- label: DIA
  params:
    symbol: DIA
post_publication_from: '2012-01-01'
prior_trials: 1
sources:
- Kelly & Clark (2011), J. Asset Management 12(2)
- Lou, Polk & Skouras (2019), JFE 134(1)
- Hendershott, Livdan & Roesch (2020), JFE 138(3)
- Boyarchenko, Larsen & Whelan (2023), RFS 36(9); NY Fed Liberty Street, July 2026
---

## Mechanism
Dealers and day traders shed inventory into the close, and whoever holds through the night carries gap risk
that cannot be traded away. The literature finds most of the US equity premium has been earned between the
close and the next open.

## Prediction
Owning SPY from each close to the next open earns a positive return after two auction trades a day and after
giving up the T-bill interest that cash would earn overnight. Nights beat days.

## Rules
Buy at every closing auction, sell at the next opening auction. Cash during the day.

## Why it may fail
The effect is famous. Funds launched to harvest it (NightShares, 2022) closed within about a year, and a 2026
New York Fed note reports the overnight drift near zero since 2021. Two trades a day make it very sensitive to
costs, and at a 5% T-bill rate cash earns about 2 bps a night. I expect this to fail after costs; it is here
partly as a check that the pipeline says no to a well-known effect that does not survive them.

## Tombstone
Not applicable unless it passes.

**Disclosure.** While checking that the engine ran, I ran this exact rule once on pre-lockbox data before this card was written, and saw its result. The parameters here are the ones used in that run, unchanged. The run is counted as a trial (`prior_trials: 1`).
