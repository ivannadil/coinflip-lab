# spread_samples.csv and half_spread_bps.json

Measured bid-ask spreads for the lab's 21 funds, sampled on 2026-11-29 from Alpaca's historical quotes
(the all-exchange feed, national best bid and offer). Made by `qlab minute spreads`
(`qlab/data/quotes.py`); the files are small and kept in git so every intraday result can name its costs.

**The sample.** Two full-length sessions drawn at random in every calendar quarter from 2016 Q1 to 2026 Q4
(88 sessions, the same for every fund; seed 7), and four moments in each: 09:31, 10:30, 13:00 and 15:30 New
York time. For each moment, ten seconds of quotes. 7,392 windows; 54 of them had no quotes (thinly traded
funds in early years); none was cut short by the page limit.

**`spread_samples.csv`.** One row per fund, session and moment: `quotes` (how many quotes were in the window),
`spread_bps` and `spread_cents` (the quoted spread weighted by how long each quote stood), `mid`, and
`complete`.

**`half_spread_bps.json`.** Per fund and year, half the median spread over that year's windows: all four
moments together, and 09:31 alone. The intraday cost model reads this file
(`IntradayCostModel.measured()`).

**What it shows** (half-spread in basis points; a basis point is one hundredth of one percent):

| Fund | 2016 | 2021 | 2026 | 2026 at 09:31 |
|---|---|---|---|---|
| SPY | 0.24 | 0.12 | 0.13 | 0.19 |
| QQQ | 0.45 | 0.18 | 0.20 | 0.28 |
| IWM | 0.43 | 0.26 | 0.23 | 0.41 |
| XLF | 2.22 | 1.37 | 0.92 | 0.94 |
| XLK | 1.12 | 0.34 | 0.44 | 1.53 |
| XLV | 0.72 | 0.39 | 0.47 | 2.52 |
| TLT | 0.38 | 0.34 | 0.60 | 0.60 |

(The first three columns leave out the 09:31 windows.) SPY's full quoted spread in 2026 is about 0.26 basis
points, close to the 0.21 its sponsor publishes. Sector funds cost three to eight times as much as SPY, and
several of them are much wider in the first minute of trading.

**Limits.** A sample of 8 sessions a year per fund, ten seconds at a time: good for a typical level, not for
bad days. Quoted spread is what a small market order pays at most; it says nothing about price moves between
the decision and the fill, which the cost model covers with a separate allowance. Re-run the command to
extend the sample: windows already in the file are skipped.
