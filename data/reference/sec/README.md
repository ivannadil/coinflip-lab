# SEC 8-K filings for the news filter R001

Made on 2026-11-30, 22:51 to 23:14 Pacific, for bank entry R001 (`research/bank/bank.yaml`): D09 leaving out stocks
that filed news with the SEC in the formation week. The owner chose SEC filings that afternoon ("Use the SEC
filings") because Alpaca's news only starts in April 2026. He was asleep when the download ran and had said to
"accept everything automatically using your best judgement", so it ran without a separate yes; the source and size
below are what a separate yes would have been asked for. Public data, no account, no key. Nothing here is a result.

## Files

| File | What it is |
|---|---|
| `cik_map.csv` | Every key of `../sp500/top200.csv` and `../sp500/ranks201-400.csv` with its company's CIK (the SEC's company number), one row per key and CIK, with the sessions the row covers (`valid_from` to `valid_to`, both included). 708 rows for 695 keys. |
| `unmapped.csv` | The two keys with no SEC filings to read, and why. |
| `filings_8k.csv.gz` | Every 8-K and 8-K/A of the map's 667 CIKs with an EDGAR filing date from 2015-10-01 (the first accepted at 18:40 New York time on 2015-09-30): CIK, accession number, form, items, acceptance time (UTC) and filing date. 89,608 rows, 1.4 MB. 331 accession numbers appear under two CIKs (co-registrants, mostly at the switches below). |

## Where it came from

- `https://data.sec.gov/submissions/CIK##########.json` and the older pages each lists (only pages whose filings reach
  2015-10-01): 687 main files (119.6 MB as served) and 581 older pages (166.0 MB). Most of the older pages are the big
  banks' bond prospectuses (JPMorgan, Morgan Stanley, Goldman Sachs), filed under the same company number.
- `https://efts.sec.gov/LATEST/search-index?keysTyped=...`, EDGAR's entity search: 813 searches (1.4 MB), by ticker
  and by company name.
- In all 2,081 requests, 287 MB as served, 43 MB gzipped in `data/cache/sec/` (not in git), each with a line in its
  `manifest.jsonl` (URL, bytes, SHA-256, time). No request was refused or missing.
- How it was asked (`qlab/data/sec.py`): the program name "CoinFlipLab paper-research script (non-commercial)" as
  User-Agent, never a person or an email; at most five requests a second (the SEC asks for at most ten); only those
  two hosts and paths, over https, redirects never followed. `www.sec.gov` (the ticker file, the company browser,
  filing index pages) refused that name with HTTP 403 at the first request, so nothing uses it. Seven requests are
  not in the manifest: that refused one, and six made by hand with the same name while testing which addresses answer
  (five entity searches and one XBRL "frames" file of 0.9 MB); nothing from them is used.

## How the map was made and checked

1. EDGAR's entity search on each key's ticker (BRK.B as BRK-B) found exactly one company with that ticker today for
   569 of the 697 keys.
2. The other 128 were found by name (the company each ticker belonged to, from the member list's dates), with the same
   search, or by a CIK whose own name history in its SEC file names the company.
3. Every match was checked against the SEC's own file of that CIK over every month the key is ranked (from three
   weeks before its first ranked month): its 10-K and 10-Q reports must run through the stretch with no gap over 200
   days, it must file 8-Ks, and its name or a former name must be the company's. The names were read by hand for
   every key whose membership ended and for every hand-checked row.
4. The checks found three kinds of trap, all fixed by hand (`qlab/data/sec.py`, `MANUAL`, with a note on each row):
   - **a ticker that now belongs to another company**: SE (Spectra Energy; now Sea Ltd), BBT (BB&T; now Beacon
     Financial), PARA (Paramount; now Parabolic Technologies), SATS (EchoStar; now Strive), LB (L Brands; now
     LandBridge), STI (SunTrust; now Solidion), APC (Anadarko; now ARKO), ADT and SNDK (older companies of those names),
     DD and DOW (the pre-2017 DuPont and Dow Chemical);
   - **a company that changed its SEC registrant inside the tested months** (a new holding company, or a merger in
     which the other company's legal entity survived): Disney 2019, Cigna 2018, Broadcom 2018, Fox 2019, Apache 2021,
     Bunge 2023, BlackRock 2024, Exxon Mobil 2026, Xerox 2019, WestRock 2018, Baker Hughes 2017, and Johnson Controls
     2016 (whose current CIK was Tyco's until the merger). Each has two rows, switched on the day the new registrant's
     filings start (its 8-K12B or the merger's closing 8-K);
   - one number of my own that was wrong (Praxair is 884905, not Viad's 884219), caught by reading the names.
5. Five coverage flags were read and accepted because they are the same company filing late or a short stretch
   (`ACCEPTED`): Baxter 2019, Kraft Heinz 2019, Super Micro 2024, Symantec 2018, and Gen Digital's seven ranked weeks.
6. Two keys are not mapped: First Republic Bank and Signature Bank filed their reports with the FDIC, not the SEC.

Checks of the times: the acceptance times are UTC. Apple's results 8-Ks show 20:30Z in summer and 21:30Z in winter,
its 16:30 New York release; and in New York time the 27,760 item 2.02 reports in the table cluster from 06:00 to
09:30 (51.7%) and 16:00 to 17:30 (40.8%), with 3.4% between 10:00 and 15:30. A test keeps that pattern (`tests/test_r001_news.py`).

To rebuild from the cache: `sec.build_map()` then `sec.build_filings()` (`qlab/data/sec.py`); it refuses to write a
map with an unchecked flag.

## When a filing counts

`qlab/stocks/news.py`: from its acceptance time, never earlier. A filing counts for the first session whose cut it does
not miss: 15:30 New York time on a full session, 12:30 on an early close, the end of the last bar D09's formation
reads, 15 minutes before the decision. Later, or on a day with no session, it counts for the next session.
