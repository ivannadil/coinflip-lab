# Stack 1: data added on the owner's yes (APPROVED.md, question 2)

Stored in the lab's cache by `qlab.data.store.refresh([...])`, the same code that keeps the 21 funds. Manifest entries
in `data/cache/manifest.json`. These funds are not in `store.UNIVERSE`, so the daily tick never refreshes or reads them;
only research reads them.

| Fund | Source | Retrieved (UTC) | Bytes stored | Rows | Range | sha256 (as stored) |
|---|---|---|---|---|---|---|
| USO | Yahoo Finance via yfinance (`qlab.data.store.refresh`) | 2026-12-12T18:02:39+00:00 | 96,673 (gzip, as stored) | 5,202 | 2006-04-10 to 2026-12-11 | c57827185ceb380d... |
| DBA | Yahoo Finance via yfinance (`qlab.data.store.refresh`) | 2026-12-12T18:02:40+00:00 | 90,663 (gzip, as stored) | 5,016 | 2007-01-05 to 2026-12-11 | ddef2711d6d36aa3... |
| UUP | Yahoo Finance via yfinance (`qlab.data.store.refresh`) | 2026-12-12T18:02:40+00:00 | 82,620 (gzip, as stored) | 4,979 | 2007-03-01 to 2026-12-11 | 314a473382074e04... |
| FXY | Yahoo Finance via yfinance (`qlab.data.store.refresh`) | 2026-12-12T18:02:41+00:00 | 83,050 (gzip, as stored) | 4,990 | 2007-02-13 to 2026-12-11 | a62e45e7c095e60f... |
| TIP | Yahoo Finance via yfinance (`qlab.data.store.refresh`) | 2026-12-12T18:02:42+00:00 | 121,348 (gzip, as stored) | 5,791 | 2003-12-05 to 2026-12-11 | ee4e0b1eaa98964d... |
| BWX | Yahoo Finance via yfinance (`qlab.data.store.refresh`) | 2026-12-12T18:02:42+00:00 | 89,682 (gzip, as stored) | 4,823 | 2007-10-11 to 2026-12-11 | cbf1c3abd77eb978... |

Checks, 2026-12-12:
- Every NYSE session from each fund's first row to 2026-12-11 is present, with no extra days.
- No price is zero or negative.
- Daily moves above 15% appear only in USO, five of them in March and April 2020 (the oil crash), and are real.
- Splits recorded: USO 1-for-8 on 2020-04-29; BWX 2-for-1 on 2016-09-29.
- Dividends recorded: DBA 8, UUP 9, TIP 204, BWX 173; USO and FXY pay none.

Not downloaded: FRED's DGS1, DGS2, DGS5, DGS7, DGS10, DGS20 and DGS30. fred.stlouisfed.org failed every request on
2026-12-12 from about 10:00 Pacific, and federalreserve.gov answered at the same time (APPROVED.md). Nothing was taken
from another source.
