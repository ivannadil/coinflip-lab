# E001: D09 on stocks it has never traded (pre-registered)

Written on 2026-11-30, after the owner's "Yes, run E001 tonight" and before any of its data was downloaded or any
of its results computed. It spells out the bank entry E001 (`research/bank/bank.yaml`) without changing it. Paper
research only. Any change needs the owner's yes and a dated note at the end.

## The question

Does D09, unchanged, beat its coin-flip twins on S&P 500 stocks it has never traded?

## The data

- **Stocks.** Each month's S&P 500 members ranked 201 to 400 by the top-200 rule: median dollar volume (raw close
  times shares) over the 60 sessions before the month's first session, among that day's members with bars on at
  least 40 of them (`qlab/research/evidence.py`, `ranked`; a test pins its ranks 1 to 200 to `top200.csv`). The
  table is `data/reference/sp500/ranks201-400.csv`, committed before the look.
- **Member list.** The lab's list (fja05680/sp500) ends on 2026-08-18; later months use the last known members, as
  league 4's final did. The refresh is a separate decision of the owner's.
- **Prices.** Alpaca's 15-minute bars (all-exchange feed, raw), daily bars and adjusted-all closes, the same files
  and corporate-action derivation as league 4, with the committed corrections table.
- **Costs.** Measured on these stocks' own quotes: two random sessions a year (the same seed, so the same days as
  the top 200), at 09:31, 10:30 and 15:30, a 10-second window of national best bids and offers each
  (`spread_samples_ranks201-400.csv`, summarised to `half_spread_bps_ranks201-400.json`, committed before the look).
  The open is charged like the close (conventions 1.4), as in the final. A stock without a sample gets the cost
  model's written fallback.

## The run

- D09's draft card and parameters, unchanged (`research/drafts/league-4/D09-trading-hours-residual-ten-sessions.md`).
- History from 2016-01-04; scored from 2016-04-01 (the first ranked month) to 2026-11-27, starting flat.
- 500 volatility-matched stock-swap twins drawn from the same band, with the twins' volatility measured with history
  (conventions 1.7: E001 is a new test, run after 1.7 was adopted).
- The look-ahead test on the whole panel.
- The look is recorded in the ledger (`lockbox_access`, id E001) before it is computed, and the run is counted as a
  trial of D09 (kind `evidence`, label `E001`).

## What counts as passing

All five of the league's listed conditions, as the bank entry names them:

1. the look-ahead test passes;
2. it makes money after costs (mean excess over cash above zero);
3. it makes money at double cost;
4. it beats its twins with p at most 0.05;
5. it makes at least 300 trades.

Reported beside them, never deciding: the t-statistic against D09's card hurdle of 3 (league 4's final also required
it; E001's entry does not list it, and this plan keeps the entry as written), beta and alpha to SPY, the twins' mean,
the worst fall, the result by year.

## What each outcome means (from `research/bank/D09-forward-test.md`)

- **Passed:** the first evidence for D09 from data it never saw. With a live checkpoint at or above its twins'
  median, the owner is asked whether D09 is "Supported".
- **Twin p above 0.5:** a retire condition; the owner decides.
- **Anything else:** D09 stays UNPROVEN, and the live forward test continues as planned.

Data checks before the look are allowed (missing files, corporate actions that look wrong). They never use a result.
Nothing about the rule, the costs or the conditions changes after the look.

## Changes to this plan

- **2026-11-30, 13:20 Pacific, before any of E001's data was downloaded, on the owner's "We can hold and add the news
  filter":** the look is held so that a news-filtered D09 (bank entry R001, as its own card) can be tested in the
  same batch, on the same stocks, before either result is seen. E001's own question, data and five conditions are
  unchanged. The news-filtered version is judged by the bank's bar for any change (p at most 0.05 divided by the
  changes of D09 tested so far, t of at least 3, its neighbours agreeing), which is far stricter, so the batch adds
  little chance of a lucky pass. If its news data turns out unusable, E001 is looked at alone, as planned.
- **2026-11-30, 13:30 Pacific, a data check (no result seen):** Alpaca's news feed, opened that day for this, starts on
  2026-04-29 for every stock probed (Apple and Alaska Air, every March from 2017 to 2026: no headlines; Apple's first
  is 2026-04-29, source fiscal.ai). It cannot mark news in 2016 to 2026, so it cannot test the filter here. The look
  stays held while the owner chooses between scheduled-event dates from SEC filings (8-K item 2.02, earnings) and
  looking at E001 alone.
- **2026-11-30, after that check, the owner: "Use the SEC filings."** The look stays held until R001's card and its
  SEC-filing dates are committed; then E001 and R001 are looked at once each, in one batch.
- **2026-11-30, evening, the data checks before the look (no result seen, none computed).** The download ended at
  17:37 Pacific with every file in place (3,537 key-years, none refused). Spreads were measured for 492 of the 553
  stocks; the rest take the written fallback (217 of 25,600 stock-months, 0.8%). Then the conventions' checks of
  corporate actions (section 1b) were run on the band, over every band month, the ten sessions after it and the 60
  before it (the twins' volatility window): every night beyond plus or minus 20% not shared by more than two band
  stocks (96 in band months, 29 more in the windows), every open-to-close move beyond 20% (51), every booked event
  whose night stays beyond 5%, and the known spin-offs of band-size members one by one. Seven 2026 nights, later
  than the checker's own knowledge, were matched to news reports (Trade Desk, Charter, Moderna, PG&E, Generac,
  Fair Isaac, Corteva). Found and fixed:
  1. **One security listed twice.** The member list names KORS and CPRI together from 2016-04 to 2018-09 (CPRI's
     listing starts in 2016, years before the rename) and CCE and CCEP in 2016-04 and 2016-05, each pair with one
     daily file. Each security now counts once (the earlier listing is kept), so in those 24 months the next stock
     by dollar volume enters at rank 400. The top 200 never had such a pair; its ranks are unchanged and still pinned
     to `top200.csv` by a test. The band now has 552 stocks.
  2. **A file that becomes another company.** Alpaca's ARNC history follows the ticker to the spun-off Arconic Corp.
     on 2020-04-01, when Arconic Inc. became Howmet (a night of -77%, then another company's prices). The band's
     ARNC_20200405 now ends on 2020-03-31, and the conventions' rule for a stock that stops trading ends a holding at
     that close (it is 0.56 of the close 20 sessions earlier, so not a failure).
  3. **Thirteen rows in the corrections table**, by its written methods: the $14.50 cash of the Coca-Cola European
     Partners merger (2016-05-31, both keys); Under Armour's UA and UAA files, which swap share classes on
     2016-12-07 (each night becomes the class's own, read from the other file); and spin-offs Alpaca misses or
     misvalues: Conduent (XRX, 2017-01-03), Delphi Technologies (APTV, 2017-12-05), Equitrans (EQT's earlier key,
     2018-11-13, the same values as EQT's own row), Ingersoll Rand from Trane (TT, 2020-03-02), Sylvamo (IP,
     2021-10-01), ZimVie (ZBH, 2022-03-01), Sandisk (WDC, 2025-02-24, from Sandisk's own open), Ralliant (FTV,
     2025-06-30) and Vylor (CTVA, 2026-10-01). The largest false nights removed: -77% (Arconic), -72% (Aptiv), -56%
     (EQT), -27% (CCE), +24% (Corteva and Under Armour's class A), +14% (Xerox), +12% (Western Digital).
  Left as they are, as in the top 200: bad opening prints with a normal close (VICI on 2023-01-24, the day the NYSE's
  opening auction failed; INFO on 2018-07-11; MCO on 2017-02-02), spin-offs whose night stays within 5% (Fortrea, at
  +2.1%), and errors outside every band month and its windows (WRK 2016-05-16, PNR 2018-05-01, the IR file's history
  before 2020-03-02, rows of an unrelated security in Newfield's file after its 2019 takeover). The band table, the
  spread files and the corrections table are committed with the code before the look; a test checks every
  "SPY's night" row and the Under Armour pair against their methods.
- **2026-12-01, after midnight Pacific, before either look (no result seen).** R001's card (commit 2e714ef), its SEC
  filing dates and company map (`data/reference/sec/`, with a README on how they were made and checked), its rule
  class, its runner (`qlab r001 run`) and their tests are committed, and a clean-room check of the filter's inputs
  agreed with the lab's code (`research/audits/R001-filter-cleanroom.md`). The owner, going to sleep at about 22:50
  Pacific on 2026-11-30, wrote: "keep running and take your time, accept everything automatically using your best
  judgement". On that word the batch look runs tonight, as the 13:30 change above says: E001 first
  (`qlab evidence run`), then R001, each recorded in the ledger's `lockbox_access` before it is computed, both on
  2026-12-01 and outside the stock bot's 12:20 to 14:00 window. The second checkout has no ledger of its own, so both
  write to the lab's (`~/coinflip-lab/var/lab.db`). E001's question, data, rule and five conditions are unchanged.
