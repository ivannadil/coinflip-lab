# League 1, round 1: 2016-04-01 to 2019-12-31

Paper trading: pretend money, real past prices. Run under the owner's approval in `research/drafts/league-1/APPROVED.md` (code a4d9374).

47 runs, each scored on the same 945 sessions; rules were handed the history from 2016-01-04. Costs are the measured bid-ask spreads plus 0.35 bp a side, and every run is repeated at double cost. 500 coin-flip twins a run.

## Result

**Finalists: L08.**

A finalist must pass the look-ahead test, make money after costs, still make money at double cost, and beat its own coin-flip twins (p at most 0.05).

## The field-wide luck test

- Best Sharpe ratio in the field: 0.96. The best of 47 rules with no edge would show about 1.16 over 3.75 years by luck alone.
- Hansen's SPA test, p = 0.414 (deciding; at most 0.05 passes). White's Reality Check, p = 0.648.
- The 16 baselines alone: SPA p = 0.197, Reality Check p = 0.607.

## Baselines, best after costs first

| Rule | Trades a day | Before costs | Costs | After costs | At double cost | Sharpe | Twin p | Look-ahead | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| L08 Buy SPY one minute after a large up opening and hold to the close unless the gap is fully given back | 0.17 | +3.76% | +0.49% | +3.27% | +2.78% | 0.96 | 0.029940119760479042 | ok | passes |
| L07 Buy SPY one minute after a large down opening and hold until the gap is filled or the close | 0.10 | +2.42% | +0.30% | +2.12% | +1.83% | 0.56 | 0.10978043912175649 | ok | fails: beat its coin-flip twins |
| L05 Own QQQ from 09:35 to the close when its first five minutes closed up, with a stop at the five-minute low | 0.50 | +2.83% | +1.77% | +1.06% | -0.71% | 0.18 | 0.20958083832335328 | ok | fails: made money at double cost, beat its coin-flip twins |
| L06 Each morning, take the equity fund with the most unusual opening volume and own it on an up first five minutes | 0.46 | +3.96% | +2.99% | +0.97% | -2.02% | 0.16 | 0.25149700598802394 | ok | fails: made money at double cost, beat its coin-flip twins |
| L02 Own SPY after it breaks above a volatility band drawn from the open, checked every half hour | 0.49 | +2.21% | +1.38% | +0.82% | -0.56% | 0.25 | 0.0998003992015968 | ok | fails: made money at double cost, beat its coin-flip twins |
| L16 Own SPY in the last half hour after an up first half hour, only on unusually volatile mornings | 0.05 | -0.06% | +0.13% | -0.20% | -0.33% | -0.14 | 0.4590818363273453 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L15 On CPI, payrolls and FOMC days, buy SPY for an hour after the first reaction to the release is a sharp fall | 0.02 | -0.16% | +0.04% | -0.20% | -0.25% | -0.21 | 0.7005988023952096 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L11 Own SPY in the last half hour after a large rise from yesterday's close to 15:30 | 0.19 | +0.10% | +0.52% | -0.42% | -0.94% | -0.32 | 0.2554890219560878 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L12 Own SPY in the last half hour after a large fall from yesterday's close to 15:30 | 0.12 | -1.98% | +0.34% | -2.31% | -2.65% | -1.19 | 0.9960079840319361 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L14 When SPY and DIA drift apart over 30 minutes, buy the one that lagged and hold it 30 minutes | 0.62 | -1.03% | +2.09% | -3.12% | -5.21% | -1.26 | 0.9341317365269461 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L01 Own SPY in the last half hour when the first half hour (from the previous close) was up | 0.55 | -1.94% | +1.54% | -3.48% | -5.02% | -1.50 | 0.872255489021956 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L10 At 15:30 buy the sector fund that has fallen most since yesterday's close and sell at the close | 0.99 | +1.94% | +6.36% | -4.42% | -10.78% | -1.22 | 0.001996007984031936 | ok | fails: made money after costs, made money at double cost |
| L04 Buy SPY when it is well below the session's VWAP and sell when it gets back to VWAP | 1.48 | -1.42% | +4.15% | -5.57% | -9.71% | -0.92 | 0.7944111776447106 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L09 Buy a sector fund for 30 minutes after a sharp 30-minute fall that SPY did not share | 1.31 | +0.03% | +8.28% | -8.24% | -16.52% | -1.69 | 0.8223552894211577 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |
| L03 Own QQQ in every minute that follows a close above the session's VWAP | 8.39 | +10.37% | +29.50% | -19.06% | -48.45% | -1.98 | 0.015968063872255488 | ok | fails: made money after costs, made money at double cost |
| L13 In each half hour, own the sector fund that has done best in that same half hour over the last 20 sessions | 11.30 | +1.96% | +74.82% | -72.76% | -147.27% | -5.97 | 1.0 | ok | fails: made money after costs, made money at double cost, beat its coin-flip twins |

## Neighbouring settings (counted as trials; cannot go through on their own)

| Run | Setting | Trades a day | After costs | At double cost | Sharpe | Twin p | Look-ahead |
|---|---|---|---|---|---|---|---|
| L01.n1 | also require the twelfth half hour (15:00 to 15:30) to be up | 0.29 | -1.47% | -2.28% | -0.83 | 0.5568862275449101 | ok |
| L01.n2 | IWM | 0.55 | -3.59% | -5.56% | -1.55 | 0.4411177644710579 | ok |
| L02.n1 | exit only when the price falls back below the band (no VWAP stop) | 0.47 | +1.21% | -0.10% | 0.36 | 0.06986027944111776 | ok |
| L02.n2 | QQQ | 0.48 | +2.96% | +1.29% | 0.66 | 0.029940119760479042 | ok |
| L03.n1 | enter only when the close is at least 5 bp above VWAP (exit below VWAP) | 3.90 | -3.32% | -16.93% | -0.38 | 0.005988023952095809 | ok |
| L03.n2 | SPY | 9.08 | -23.65% | -49.08% | -3.30 | 0.5189620758483033 | ok |
| L04.n1 | enter only twice as far below VWAP | 0.74 | -2.44% | -4.52% | -0.44 | 0.590818363273453 | ok |
| L04.n2 | QQQ | 1.44 | -8.01% | -13.08% | -1.00 | 0.9021956087824351 | ok |
| L05.n1 | SPY | 0.50 | +1.09% | -0.34% | 0.26 | 0.16966067864271456 | ok |
| L05.n2 | fifteen-minute opening range | 0.52 | +0.74% | -1.07% | 0.12 | 0.20359281437125748 | ok |
| L06.n1 | opening relative volume at least 2.0 | 0.21 | -0.26% | -1.64% | -0.06 | 0.23353293413173654 | ok |
| L06.n2 | all 21 funds, bonds and gold included | 0.46 | +0.71% | -1.95% | 0.15 | 0.05189620758483034 | ok |
| L07.n1 | only gaps of at least two standard deviations | 0.03 | +2.71% | +2.62% | 0.96 | 0.003992015968063872 | ok |
| L07.n2 | hold to the close, no exit at the fill | 0.10 | +2.84% | +2.54% | 0.55 | 0.05189620758483034 | ok |
| L08.n1 | only gaps of at least two standard deviations | 0.03 | -0.26% | -0.33% | -0.15 | 0.6207584830339321 | ok |
| L08.n2 | QQQ | 0.16 | +4.15% | +3.60% | 0.80 | 0.05588822355289421 | ok |
| L09.n1 | only falls of at least three residual standard deviations | 0.32 | -1.50% | -3.46% | -0.59 | 0.6187624750499002 | ok |
| L09.n2 | hold 60 minutes | 1.09 | -3.09% | -9.97% | -0.51 | 0.36926147704590817 | ok |
| L10.n1 | signal measured to 15:30 instead of 15:00 | 0.99 | -4.21% | -10.63% | -1.14 | 0.001996007984031936 | ok |
| L11.n1 | rise of at least half a daily standard deviation | 0.33 | -0.98% | -1.91% | -0.60 | 0.2834331337325349 | ok |
| L11.n2 | QQQ | 0.17 | -0.41% | -1.02% | -0.28 | 0.31137724550898205 | ok |
| L12.n1 | fall of at least half a daily standard deviation | 0.22 | -1.61% | -2.23% | -0.74 | 0.8063872255489022 | ok |
| L12.n2 | IWM | 0.13 | -1.98% | -2.44% | -1.06 | 0.9580838323353293 | ok |
| L13.n1 | yesterday's same half hour only (one-day lag) | 11.11 | -63.85% | -137.17% | -4.99 | 0.49700598802395207 | ok |
| L13.n2 | skip the first half hour (flat 09:30 to 10:00) | 10.37 | -69.87% | -137.36% | -6.59 | 1.0 | ok |
| L14.n1 | QQQ and XLK | 0.48 | -1.93% | -4.14% | -0.61 | 0.5828343313373253 | ok |
| L14.n2 | only gaps of at least three standard deviations | 0.14 | -1.22% | -1.69% | -1.11 | 0.9680638722554891 | ok |
| L15.n1 | any fall (threshold 0) | 0.05 | +0.19% | +0.06% | 0.11 | 0.24550898203592814 | ok |
| L15.n2 | hold 30 minutes | 0.02 | -0.12% | -0.17% | -0.19 | 0.6806387225548902 | ok |
| L16.n1 | unusual volume instead of unusual volatility | 0.06 | -0.22% | -0.40% | -0.16 | 0.42115768463073855 | ok |
| L16.n2 | ratio 2.0 | 0.02 | -0.37% | -0.42% | -0.39 | 0.8562874251497006 | ok |

## Baselines after costs, by year

| Rule | 2016 | 2017 | 2018 | 2019 |
|---|---|---|---|---|
| L01 | -1.79% | -3.43% | -5.75% | -1.92% |
| L02 | -0.23% | -1.32% | +4.28% | +0.25% |
| L03 | -22.22% | -21.65% | -12.28% | -10.07% |
| L04 | +0.30% | -0.33% | -19.81% | +0.54% |
| L05 | +3.42% | -2.93% | -1.99% | +5.07% |
| L06 | -1.37% | +1.63% | -3.98% | +7.04% |
| L07 | -2.40% | +0.88% | +9.23% | +0.42% |
| L08 | +2.37% | +3.87% | +1.76% | +4.25% |
| L09 | -5.95% | -9.60% | -11.40% | -2.99% |
| L10 | -2.37% | -4.38% | -11.13% | +1.88% |
| L11 | +0.17% | -1.77% | +1.13% | -1.10% |
| L12 | +0.26% | -1.96% | -6.26% | -0.57% |
| L13 | -46.80% | -52.11% | -61.44% | -35.60% |
| L14 | -2.50% | -2.62% | -6.29% | -0.14% |
| L15 | -0.51% | -0.12% | +0.23% | -0.38% |
| L16 | -0.17% | -0.09% | -0.08% | -0.42% |

Trades over the scored sessions count toward the history rule (at least 300 over rounds 1 and 2 together). Every run is recorded as a trial in the ledger.
