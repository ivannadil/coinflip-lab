---
id: H037
title: Own a top-200 stock from five sessions before its predicted earnings report through the session that carries the report
family: event_risk_premium
status: AWAITING_DATA
novelty: transplant
engine: stocks
strategy: predicted_earnings_window
params:
  bar_minutes: 30
  predict_days: 364
  lead_sessions: 5
  late_cap_sessions: 5
  cluster_gap: 20
  quiet_sessions: 40
  cycle_min: 50
  cycle_max: 75
  places: 40
'null': custom
t_hurdle: 2.0
drafted: '2026-12-04'
registered: '2026-12-04'
post_publication_from: '2017-01-03'
universe: top200
scored_pre_lockbox: ['2017-01-03', '2021-12-31']
scored_lockbox: ['2022-01-03', '2026-11-27']
replication_universe: ranks201-400
benchmarks:
- SPY
neighbors:
- label: enter two sessions before the predicted report
  params:
    lead_sessions: 2
- label: enter ten sessions before the predicted report
  params:
    lead_sessions: 10
- label: give up two sessions after the predicted report
  params:
    late_cap_sessions: 2
- label: give up ten sessions after the predicted report
  params:
    late_cap_sessions: 10
sources:
- Frazzini & Lamont (2007), NBER w13090, "The earnings announcement premium and trading volume" (predicted-date method)
- Barber, De George, Lehavy & Trueman (2013), JFE 108(1) (global evidence; predicted dates)
- Savor & Wilson (2016), JF 71(1) (announcers earn a premium for market risk)
- Liu, Mao, Tang & Zhou (2023), working paper (S&P 500, 2010-2021; 12 bp in the release session against 4 bp)
- Gutierrez & Pfiffer (2024), working paper (large firms 0.16% a week, t 2.36, 1995-2022; initial reporters only since 2009)
- Ogneva, Xia & Ye (2024), working paper (top 500 after 2004, 0.30% a week VW, t 3.90)
- Heitz, Narayanamoorthy & Zekhnini (2020), working paper (2005-2016 about zero)
memory_checked: [D03, D08, R001, H005, H006, H013, H023, H025, H027, H028, D04, D06]
---

> Registered 2026-12-04 by the weekly research sprint (run early on the owner's request). **Not run.** Status
> AWAITING_DATA: see "Blocked on". The rules below are fixed now, before any result exists, so that whatever is
> decided about the block cannot be fitted to an outcome. Literature: `research/papers/2026-12-04-earnings-announcement-premium.md`
> (verdict CONTESTED).

## Blocked on

The lab's gates were written for funds with 20 or more years of history. The stock data starts on 2016-01-04
(Alpaca). Two gates cannot be met by any stock card as written:
- **G1** asks for 10 years of history before the lockbox; the stock years before the lockbox are 2016 to 2021 (this
  rule needs a year of filings first, so 2017 to 2021).
- **G5** asks for a profit in the development period, which `qlab/config.py` ends on 2015-12-31, before any stock data.

Run as written, the card would be REJECTED by G5 whatever the stocks did, and a rejected idea may not come back. So it
waits for the owner's ruling on how a stock card meets G1 and G5 (PROJECT_STATUS.md "Needs you"), or for ten years of
stock history before 2022, which does not exist. Nothing has been computed from prices.

## Mechanism

Who is on the other side, and why it persists:
- **Risk.** A firm's report moves its price by several per cent overnight, and part of that move is shared with the
  market (Savor and Wilson: announcers' news tells investors about other firms too). Holders of the stock over the
  report carry a jump they cannot diversify away in the days it happens; option prices show investors pay to avoid it
  (Liu, Mao, Tang and Zhou: about 15 bp per report priced in advance in S&P 500 options, 2010 to 2021). The premium is
  the price of that risk, paid by investors who sell or hedge before reports.
- **Attention.** Reports draw attention and buying from investors who buy what is in the news and rarely sell short
  (Frazzini and Lamont; Barber et al.), so buying pressure arrives around the report.
- **Why a small trader can hold it.** The trade is one closing-auction buy and one closing-auction sell per report in
  the most traded stocks. Nothing needs speed.

## Originality

A transplant: a published effect (1970s to about 2004 in all stocks; contested since) tested in the lab's own
universe (each month's 200 most traded S&P 500 members), period (2017 to 2026) and costs, with dates the lab already
holds (SEC 8-K item 2.02 acceptance times, `data/reference/sec/`). The registry has no firm-level announcement test;
the index-level announcement rules (FOMC, CPI, payrolls in SPY and TLT: H005, H006, H013, H023, H025, H027, H028) are
a different mechanism (one market-wide announcement, not hundreds of firm reports). D03 and D08 (dividend run-ups)
share the shape "buy before a dated event" but not the reason: they were about dividend demand. This card does not
rescue them.

## Prediction

When a top-200 stock's report is predicted (from the same quarter a year earlier) to come within the next five
sessions, holding it from that close through the session that carries the report earns more, after costs, than the
same holding periods spent in random top-200 stocks of the same volatility.

## Rules (the sessions whose returns are earned)

Inputs on session d: `known["sec_202"]` (1 on the session an 8-K with item 2.02 counts for: the first session whose
15:30 cut is at or after the filing's acceptance time; `qlab/stocks/news.py`), the month's universe U, the rank, and
the last trade by 15:30. Code: `qlab/stocks/earnings_rules.py`, class `PredictedEarningsWindow`.

1. **Event sessions.** A session with the flag is an event session: a report after the close lands on the next
   session, whose overnight return carries it; a report before the open lands on its own session. A **start** is an
   event session with no other flag in the 20 sessions before it (later 2.02 filings in the same weeks are
   amendments, preliminary results or slides).
2. **Prediction.** For each start e: p = the first session on or after the calendar date of e plus 364 days (the same
   weekday of the same week a year on).
3. **Entry** at the 15:45 decision and closing auction of session d = p - 5 (counted in sessions), if on d the stock
   is in U, traded by 15:30, has had no flag in the last 40 sessions up to and including d, and its latest start up to
   d lies 50 to 75 sessions before p (it still reports quarterly on last year's cycle).
4. **Exit** in the closing auction of the first later session with a flag (that session's night and day are held: the
   reaction), or of p + 5 if no flag has come by then.
5. **Held:** night[d+1], day[d+1], ..., night[x], day[x], where x is the exit session. Every return between the two
   closing auctions.
6. **Size:** 1/40 of capital each, at most 40 at once; more entries than free places: lower rank first (the more
   traded stock), then the key name. A held stock is not bought twice. Cash earns the T-bill rate.

## When each input is known

The flags: from the filing's acceptance time, read-ahead 0 (the look-ahead test corrupts every later session of
them). The calendar: known in advance. U and rank: the month's, fixed before the month. The decision reads nothing
after 15:30 of the decision day.

## Coin-flip twin

The lab's stock-swap twin (`qlab/stocks/twins.py`, the default of league 4 and E001): the same entry and exit
moments, each holding swapped for a random stock from the same day's top 200 in the same volatility fifth (history
included, conventions 1.7). 500 twins. It keeps the timing, the number of holdings and the exposure, and randomises
the one choice the hypothesis is about: which stocks are about to report. (Listed as `custom` because the card parser
knows only the fund twins' names.)

## Baseline parameters and why

- 364 days: Frazzini and Lamont's predicted date (same quarter a year earlier), right about the month 80% of the time
  and about the week a little under half the time (scout note, items on predicted dates).
- Five sessions before: the old samples put a large share of the premium in the days before the report; the newer
  ones put it in the release session. Five sessions holds both without guessing which.
- Five sessions after p: the predicted week is often wrong by a week; the exit on the actual flag means the extra
  days cost nothing when the report comes on time.
- 40 places of 2.5%: about 800 reports a year in the top 200, about 6 to 11 sessions each, so on average about 20 to
  35 holdings, more in the peak weeks of each season. Rank order keeps the most liquid when places run out.
- Quiet 40 and the 50-to-75 cycle: D08's check that the firm is still on its quarterly cycle, and that this quarter's
  report is not already out.

## Expected trades, costs and feasibility

- **Signal count (no returns read), top 200, 2017-01-03 to 2021-12-31** (2026-12-04, from the positions alone):
  2,833 trades (515 to 591 a year), about 6.1 nights each, 13.7 holdings on average, all 40 places full on 8.7% of
  sessions; 94.3% of exits fall on an actual report session. Neighbours: lead 2 3,098 trades; lead 10 2,246; late
  cap 2 2,913; late cap 10 2,803. Before this count the class's default late cap was 2 while this card said 5; the
  default was set to the card's 5 (the card's parameters rule in any run).
- **Costs:** two closing-auction trades per report, the measured half-spread of each stock (about 1 to 5 bp a side for
  the top 200), so about 3 to 8 bp per report against a published gross premium of about 10 to 30 bp per report in
  large stocks since 2010. The edge per trade is not three times the round trip at the low end of the literature: a
  stated risk, not a reason to change the rule.
- **Power (from published numbers, no lab data):** with a holding of about 8 sessions and a per-report standard
  deviation of about 6% (a report-night jump of about 4 to 5% and the days around it), t = 2 needs about
  (2 x 6% / premium)^2 reports: about 5,800 at 15 bp net, 1,400 at 30 bp net. Five years of the top 200 give 2,833
  (counted below). So the pre-lockbox test can pass only if the premium is in the upper half of the published range
  (about 25 bp net or more); the lockbox (about 2,700 more) and ranks 201 to 400 (about 5,500 over ten years) are what
  could take it towards t of 3.

## Why it may fail

- The scout's verdict is CONTESTED: about zero for 2005 to 2016 in one study (Heitz et al.), 8 to 16 bp in others,
  30 bp in one; negative in 2021 and 2025 in a practitioner's count.
- Predicted dates miss the exact week about half the time; firms that report later than expected report worse news
  (Johnson and So): the rule leaves them at p + 5, but those it holds and that slip lose.
- Only early reporters in each season earned it after 2009 (Gutierrez and Pfiffer); this baseline holds all.
- Volatility-matched twins: a report week is more volatile than the twin's ordinary weeks, so the twins' spread is
  wide and a small premium is hard to separate from luck.

## Order of tests once unblocked

1. Pre-lockbox gates on the top 200, 2017-01-03 to 2021-12-31 (G0 to G10 as the owner rules for stock cards).
2. The clean-room audit before the lockbox.
3. The one lockbox look: the top 200, 2022-01-03 to 2026-11-27.
4. A replication look, once: the same rule unchanged on ranks 201 to 400 (unseen by every rule but D09 and R001),
   2017-01-03 to 2026-11-27. A pass there is a second, independent piece of evidence; a fail is reported beside the
   lockbox and retires the card.
5. The red-team memo.

## t hurdle

2.0: a replication of a published effect (CLAUDE.md). The owner's bar for "proven" (t of 3 over the lab's whole
record) would need the lockbox and the replication universe together.

## Tombstone

Kill rules from the bootstrap if it ever reaches shadow. Retire if the SEC stops tagging results releases as item
2.02, or if US firms stop reporting quarterly (the SEC's 2025-2026 discussion of semi-annual reporting is the
structural risk to watch).
