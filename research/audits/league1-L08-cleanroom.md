# Clean-room check of league 1's finalist, L08 (2026-11-29)

Paper trading only. Script: `research/audits/league1_L08_cleanroom.py`; numbers:
`research/audits/league1_L08_cleanroom.json`.

## What was done

L08 (buy SPY one minute after a large up opening, hold to the close unless the whole gap is given back) was
recomputed in plain pandas from its draft and sections 4 to 6 of `research/CONVENTIONS-INTRADAY.md` alone. The
script does not import the intraday engine, the panel builder, the rule classes or the cost model. It reads the
raw minute files, the daily file's open, close and dividend, and the measured half-spread table.

## Result

| | Trades | After costs a year | Before costs a year | Sharpe | Win rate |
|---|---|---|---|---|---|
| Round 1, engine | 164 | +3.2709% | +3.7610% | 0.957 | 0.579 |
| Round 1, clean room | 164 | +3.2987% | +3.7889% | 0.967 | 0.579 |
| Round 2, engine | 70 | +4.6940% | +5.0627% | 0.694 | 0.686 |
| Round 2, clean room | 70 | +4.6940% | +5.0627% | 0.694 | 0.686 |

Round 2 matches exactly. Round 1 has the same 164 trades on the same days; 162 of them match to the last
decimal. Two differ:

- **2016-10-27.** Yesterday's close was 213.74. The close of minute 39 was 213.74, exactly the level at which the
  gap counts as given back ("P[m-1] <= C0"). The engine's level was 213.7399, because it rebuilt yesterday's close
  from Yahoo's rounded dividend-adjusted closes, so it waited one more minute and sold at 213.62 instead of 213.74.
- **2017-04-05.** The same tie at 235.48 (the close of minute 351).

The effect is 0.03 points a year on L08 in round 1, in the engine's disfavour. L08 passed round 1 either way and
failed round 2 either way (twins p 0.106, and 234 trades over both rounds against the 300 required), so **no
verdict changes**.

## What changed because of it

- The intraday panel now computes `overnight` and `day_return` from the daily file's open, close and dividend
  directly, with the same definition (conventions version 1.4, `qlab/intraday/panel.py: exact_daily_returns`).
  On all 21 funds since 2016 the two versions agree to about one part in a million; with the new version the
  engine resolves both ties the way the clean room does.
- That does not make ties safe: the daily file's prices carry float rounding of their own (about one part in a
  hundred million), and the first minute's open need not equal the official open. Conventions 1.4 therefore ask
  every new rule that compares a price with a level built from another day's prices to treat prices within one
  part in ten million of the level as equal to it.
- League 1 is not re-run. It ran under version 1.3 (code a4d9374 and 0c1243a), and its records say so.
