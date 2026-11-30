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
