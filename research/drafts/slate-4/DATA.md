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
