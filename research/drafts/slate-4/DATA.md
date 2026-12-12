# Slate 4: data downloaded for this week's cards (on the owner's yes, research/drafts/slate-4/APPROVED.md)

| File | Source | Retrieved | Bytes as served | Rows | Range | sha256 (as stored) |
|---|---|---|---|---|---|---|
| data/reference/fred/T10Y3M.csv | https://fred.stlouisfed.org/graph/fredgraph.csv?id=T10Y3M (FRED, Federal Reserve Bank of St. Louis; 10-year minus 3-month constant-maturity Treasury spread, percentage points) | 2026-12-11 about 15:10 Pacific | 186,905 | 11,725 (487 days without a value, "." in the file) | 1982-01-04 to 2026-12-11 | 9493af461ccbc9d1cd5982af602227452f5ce2ad083ac52f00be1fc11878abf2 |

Stored for research in the lab's cache as the data-only series `T10Y3M` (value as open, high, low, close and
adjusted close; volume, dividend and split zero; the 487 empty days dropped, so the strategy fills forward), through
`qlab.data.store._write`, which recorded its source and checksum in `data/cache/manifest.json` (cache sha256
4e80bf01...). Never traded. The live tick does not download or read it.

Not downloaded, and why:
- **Cboe's strategy index histories (PUT, BXM, WPUT, PPUT, CLL1M, ...).** No public file was found: Cboe's pages point
  to its paid DataShop, and its methodology documents forbid using its index data as input to AI models without its
  written consent (research/papers/2026-12-11-option-selling-tail-and-cboe-indexes.md, facts 5 and 6). H040 uses a
  model built from the lab's own SPY, VIX and T-bill series instead.
- **Daily bars for more ETFs (countries, commodities).** Not needed by any card written this week. Country funds
  traded far wider than the lab's 1.5 bp cost in 1996-2005, which the cost convention does not cover (a decision for
  the owner before any country card).

## Correction, 2026-12-11 about 16:05 Pacific: how T10Y3M is stored (a bug found in the first run, fixed, rerun)

The first batch run (15:59) gave H039 and H041 a mean of "nan": FRED has no value on 38 sessions since 2002 when the
bond market was closed and the stock market open (Columbus Day, Veterans Day), and the spread was exactly 0.00 on 7.
The engine computes a return for every column in the panel, the data-only spread column included; its weight is
always 0, but 0 x NaN and 0 x infinity are NaN, which made those days, and so the whole mean, NaN. Those two runs
(H039: 4 trials, H041: 2) stay in the ledger as counted trials, with their NaN numbers, and their REJECTED verdicts
were artifacts of the bug, not results.

The fix is to the stored data only (no code, rule or card change): the series is forward-filled onto every NYSE
session (the card's own rule: "Missing values are filled forward from the last published value"), and an exact
0.00 is stored as -0.000001 (the cache keeps six decimals, so -1e-9 was rounded back to 0). Both give the same
decision at every threshold the card declares (0, 0.5, 1.0): checked by recomputing H039's decisions at all three
thresholds with the first storage and the corrected one (identical on every session to 2021-12-31). The corrected
cache series: 9,305 rows, 1990-01-02 to 2026-12-11, sha256 e6a4ff3a.... H039 and H041 were then rerun with
`--rerun` (counted as new trials), and the batch's false-discovery check recomputed across all four cards.
