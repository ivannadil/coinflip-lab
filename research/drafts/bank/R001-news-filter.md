---
id: R001
title: D09 with one change. Each session leave out the stocks that filed an SEC 8-K with item 2.02 (results), 4.02 (earlier accounts no longer to be relied on) or 5.02 (a director or officer leaving or joining) during the five formation sessions
family: liquidity_provision
status: CARD
bank_entry: R001
changes: D09
touches: component:eligibility
novelty: conditioned
engine: stocks
strategy: trading_hours_residual_reversal_news
params:
  bar_minutes: 30
  component: trading_hours
  signal: residual
  formation_sessions: 5
  hold_sessions: 10
  picks_per_session: 2
  max_positions: 20
  beta_window: 120
  beta_min_sessions: 80
  news_items: ['2.02', '4.02', '5.02']
  news_sessions: 5
'null': stock_swap
t_hurdle: 3.0
p_bar: 0.05
drafted: '2026-12-01'
mechanism_date: '2026-11-30'
test_data: [ranks201-400-2016-2026, live-from-2026-11-30]
motivated_by: [top200-2016-2019, top200-2020-2021, top200-2022-2026]
post_publication_from: '2016-04-01'
neighbors:
- label: results only (item 2.02), the bank's first wording
  params:
    news_items: ['2.02']
- label: any 8-K, whatever its items
  params:
    news_items: ['any']
- label: three sessions (today and the two before)
  params:
    news_sessions: 3
- label: ten sessions (the formation and the five before it)
  params:
    news_sessions: 10
sources:
- Chan (2003), JFE 70(2) (EconPapers record; abstract)
- Savor (2012), JFE 106(3) (abstract and the CFA Institute digest)
- Boudoukh, Feldman, Kogan & Richardson (2013), NBER w18725, and the 2019 RFS version (abstracts and NBER Digest)
- Tetlock (2010), RFS 23(9) (abstract)
- Jegadeesh, Luo, Subrahmanyam & Titman (2025), RFS 38(12) (abstract; the "nearly 70%" figure from a secondary summary)
- Dai, Medhat, Novy-Marx & Rizova (2024), FAJ 80(2) (abstract and the authors' Q&A, PRACTITIONER)
- So & Wang (2014), JFE 114(1) (abstract)
- Martineau (2022), Critical Finance Review (via the 11-29 note)
- Christensen, Timmermann & Veliyev (2025), JFE 167 (full text, about 80% read)
- Kwon & Tang (2025), Review of Economic Studies (abstract)
- Palmrose, Richardson & Scholz (2004), JAE 37(1) (record; numbers UNVERIFIED)
- Fahlenbrach, Low & Stulz (2017), RFS 30(7) (abstract)
- Lerman & Livnat (2010), RAST 15(4) (abstract)
- Segal & Segal (2016), RAST 21(4) (abstract)
---

## Why this card exists

Written on 2026-11-30 and 2026-12-01, before any of R001's results and before E001's look. Paper research only.

- **The owner's idea** (2026-11-30): do not buy a stock that is falling on bad news, "not just a company that just got
  caught up in a scandal". It is bank entry R001 (`research/bank/bank.yaml`), opened that day with its reason written
  first. Alpaca's news only starts in April 2026, so the owner chose SEC filings ("Use the SEC filings") and the three
  8-K items: 2.02 (results), 4.02 (restatements) and 5.02 (departures). The bank's first wording named earnings only;
  that wording is this card's first neighbour.
- **One change of D09**, in one component: which stocks are eligible. Everything else is D09's card
  (`research/drafts/league-4/D09-trading-hours-residual-ten-sessions.md`) and its class, unchanged.
- **Tested once, on data D09 was never judged on**: each month's S&P 500 ranks 201 to 400, 2016-04-01 to 2026-11-27,
  in one batch with E001 (`research/bank/E001-plan.md`), and then, only if adopted, live. It is never run on the top
  200 before 2026-11-30, where D09 failed its final. **It is not a rescue of D09**: its result changes nothing about
  D09's verdict on the top 200, and it cannot make D09 itself more proven.
- **Memory checked first** (`qlab memory search` for earnings, news, announcement, filing, reversal, residual, drift,
  scandal; `memory show D09`): D09 (FAILED_FINAL; its edge over its twins was small and spread over every kind of
  market; beta 1.3), its relatives D01, D05 and D07 (rejected), the fund-level reversal rules H008 and H017 to H020
  (rejected), H005, H006, H013, H024 and H027 (rules timed on scheduled announcements: FOMC, CPI and payrolls; all
  rejected), E001 (waiting) and R002 to R004 (ideas).
  No rule in the lab has used news or filings before. The memory shaped no parameter here.
- **The literature scout ran first**: `research/papers/2026-11-30-reversal-after-news-and-sec-filings.md`.

## Originality

A known effect conditioned on a state its mechanism says should matter. That moves without news reverse and moves with
news continue is published (Chan 2003; Savor 2012; Boudoukh et al.; Jiang, Li and Wang 2021). No opened source tests it
on large US stocks after 2010, at five sessions, on open-to-close returns, or with 8-K acceptance times as the news
clock, which is what this card does.

## Mechanism

- **Who is on the other side.** D09 buys the stocks that fell most against their sector fund during trading hours this
  week. It is paid for absorbing selling that carries no news about the company: a fund meeting redemptions, a forced
  sale, a large seller working an order. Those prices tend to come back.
- **Where that fails.** When the fall comes with company news, the seller may know something. The price has moved to a
  new value and need not come back, or may keep going. An 8-K with results (2.02), a restatement (4.02) or a director
  or officer change (5.02) dates such news. Leaving those stocks out should leave D09 with more of the falls it is paid
  for.
- **What the literature says about this exact setting** (the scout's note, abstract level for most sources):
  - ALIVE as a direction: reversal is weaker after news or earnings in every opened sample, to about 2020 (Chan;
    Savor; Boudoukh et al. on S&P 500 members 2000-2009; Jegadeesh et al. "nearly 70%" weaker after earnings months,
    secondary). Mostly strongest in small, illiquid stocks.
  - DEAD: classic post-earnings drift in large US stocks since about 2006-2010 (Martineau 2022; Subrahmanyam 2025 outside
    microcaps; Christensen et al. 2025: S&P 500 earnings news priced within seconds, flat after the spread since 2016).
  - The timing works against a clean flag: most results come out of hours, and public news explains about half of
    overnight but an eighth of trading-hours idiosyncratic moves (Boudoukh et al. 2019). D09's signal leaves the nights
    out, so much of the news is already outside it. Items 4.02 and 5.02 can be filed up to four business days after the
    event. Item 5.02 also covers routine appointments, elections and pay plans.
  - CONTESTED, weak evidence: further falls after 4.02 restatements and after 5.02 departures.
  - So **the prior that this filter helps D09 on these stocks is weak**. The test is how the lab finds out; nothing in
    the card was tuned to the literature's numbers.

## Prediction

On S&P 500 ranks 201 to 400, 2016-04-01 to 2026-11-27, after costs and over cash: D09 without the stocks that filed an
8-K with item 2.02, 4.02 or 5.02 in its five formation sessions beats 500 volatility-matched coin-flip twins with p at
most 0.05 and a t-statistic of at least 3, and each of the four neighbours below makes money after costs, their median
at least half the baseline's.

## Rules

D09's rules exactly (D05's "Rules" section with `hold_sessions: 10` and `picks_per_session: 2`), with one change at the
first step of the decision at 15:45 of every session d (12:45 on an early close):

1. **Eligible**: as D09 (U[d,k] = 1; a sector 0 to 8; the month's beta defined; the residual defined), **and no listed
   8-K counted for any of the sessions d-4 to d** (`news_sessions` of them, today included).
2. to 4. As D09: the two lowest residuals among the eligible keys not already held with a later exit are today's picks;
   a pick whose exit is today is renewed for ten more sessions with no trade; a held key whose exit is today and that is
   not a pick is sold in the closing auction; a pick not held is bought in it; 1/20 each.

So a stock with a listed filing in its window is neither bought nor renewed (it is sold at its exit close). A held
stock is never sold early because of a filing: the change touches eligibility only.

- **A listed 8-K**: form 8-K (an 8-K/A amendment never counts), whose items, as EDGAR lists them, include 2.02, 4.02 or
  5.02 (the neighbour "any 8-K": any items).
- **The session it counts for**: the first session whose cut is at or after its EDGAR acceptance time. The cut is
  15:30 New York time on a full session and 12:30 on an early close: the end of the last bar D09's formation reads,
  15 minutes before the decision. A filing accepted after a cut, or on a day with no session, counts for the next
  session (`qlab/stocks/news.py`).
- **Which company a key is**: `data/reference/sec/cik_map.csv`, by sessions (`data/reference/sec/README.md` says how
  each of the 697 keys was matched and checked). Two keys have no SEC filings to read: First Republic Bank and
  Signature Bank reported to the FDIC. They are in the band for 65 of its 25,600 stock-months; the filter never blocks
  them, including through their 2023 failures.
- **Which returns are earned**: as D09. A key bought at the close of session j earns the close-to-close total returns of
  sessions j+1 to j+10, plus ten more for each renewal.

## Neighbours (declared before any run; one step either side of the baseline on each of its two settings)

| | Items | Sessions | Share of the band's stock-sessions it blocks |
|---|---|---|---|
| Baseline | 2.02, 4.02, 5.02 | 5 | 12.5% |
| n1 | 2.02 (results only) | 5 | 8.3% |
| n2 | any 8-K | 5 | 22.4% |
| n3 | 2.02, 4.02, 5.02 | 3 | 7.6% |
| n4 | 2.02, 4.02, 5.02 | 10 | 23.9% |

The shares are base rates counted on 2026-11-30 from the filing dates and the band table alone (every stock-session of
every band month, no prices, no picks). Among the week's biggest falls the shares should be higher.

## When each input is known

- Prices, volumes, the universe, the sector and the beta: as D09 (`research/CONVENTIONS-STOCKS.md` section 3).
- Filings: from their acceptance time, by the rule above. Their flags (`known["sec_202"]`, `["sec_402"]`,
  `["sec_502"]`, `["sec_any"]`) have a read-ahead of 0, so the look-ahead test corrupts every later session of them.
  `tests/test_r001_news.py` also checks every committed filing against its session's cut, that moving, removing or adding
  filings after a moment never changes a decision before it, and that a planted rule reading the next session's
  filings is caught.
- The company map was made on 2026-11-30 from the SEC's files of that night. It uses which registrant a company had in
  each stretch, never anything about prices. EDGAR keeps an 8-K as filed; corrections arrive as 8-K/A, which never count.

## Coin-flip twin

`stock_swap` with volatility quintiles, 500 twins, from the same band, the twins' volatility measured with history
(conventions 1.7): the same twins E001 uses.

## Baseline parameters and why

- D09's parameters, unchanged.
- `news_items` 2.02, 4.02 and 5.02: the owner's three items of 2026-11-30.
- `news_sessions` 5: the formation window itself, so the filter and the signal cover the same sessions.

## Expected trades, costs and feasibility

- D09 made about 470 entries a year (D05.n3 in round 1). The filter only changes which stocks fill the two daily
  places, so expect about the same count: roughly 4,500 to 5,000 entries over the 10.6 years, far above the 300 the
  lab asks for.
- Costs: the band's own measured spreads (`half_spread_bps_ranks201-400.json`), the open charged like the close, as
  E001.
- The data exists for 695 of the 697 keys (above). It needs no download beyond the SEC files of 2026-11-30.
- If it went live, the bot would also need the day's 8-Ks before 15:47 New York time from the same SEC files. That is
  not built.

## How it is judged (research/bank/bank.yaml and E001-plan.md; nothing else decides)

Adopted, as a challenger only, if all four hold:

1. the look-ahead test passes, on every run;
2. the baseline beats its twins with **p at most 0.05 / n**, where n counts D09's rule-lane trials up to and
   including this one. R001 is D09's first, so **n = 1 and the bar is 0.05**. R001 counts as one trial: a neighbour
   can never be adopted in its place, it can only stop the baseline;
3. the baseline's **t-statistic is at least 3** (D09's hurdle);
4. **the neighbours agree**: each makes money after costs, and their median is at least half the baseline's (gate
   G7's rule).

Reported beside, never deciding: double cost, the trade count, the twins' mean, beta and alpha to SPY, the worst fall,
each year, the share of the band the filter could see, and R001 minus D09 on the same stocks and sessions (E001's
series, taken in the same batch).

- **If adopted**: R001 may run beside D09 in shadow, from zero, on the owner's yes. It never replaces D09 directly and
  never inherits D09's record.
- **If not**: R001 is rejected and stays in the ledger. The bank records one tested change of D09 (four left). D09 is
  unchanged, and E001's reading stands on its own.

## Why it may fail

- Earnings drift has been gone in large US stocks for over a decade, so the stocks it leaves out may come back just as
  well.
- Most results news lands overnight, outside D09's trading-hours signal, so much of the news is already gone before
  the filter.
- The filter may throw away the biggest overreactions, the ones that reverse most (So and Wang: reversals six times
  larger across announcements, in another window).
- Item 5.02 is mostly routine (pay plans, new directors), so it blocks good candidates at random. Items 4.02 and 5.02
  can arrive days after the event.
- Fewer candidates means the places go to smaller falls.
- The bar is high: D09 itself reached t 1.44 on the top 200's final.

## t hurdle

3.0, D09's.

## Tombstone

If adopted and run as a challenger: the stock bot's stop rules apply to it as they do to D09 (`docs/STOCK-BOT.md`). It
retires if it is below its twins' median at its 252-session checkpoint (as in `research/bank/D09-forward-test.md`), or
if the SEC's acceptance times stop being available before the decision.

## Sources note

Every source is from the scout's note, which says how each was read. Only Christensen et al. was read in full; the rest
are abstracts, records or secondary summaries, and several numbers are marked UNVERIFIED there (Chan's sample and
sizes, the "nearly 70%" of Jegadeesh et al., Palmrose et al.'s figures). No number from a source sets a parameter.

## Clarifications written before the look (2026-11-30, 23:45 Pacific; no result seen)

The clean-room check of the filter's inputs (`research/audits/R001-filter-cleanroom.md`: 120 stock-days, the baseline
and the four neighbours, 600 answers) agreed with the lab's code on every answer. It asked for two readings to be
written down. Both are what the code committed in c795b67 already does, so no rule changes.

1. **Which company a filing belongs to when a key has two registrants.** A filing belongs to the key when its CIK is
   the key's CIK on the session the filing counts for (`valid_from` to `valid_to`). So the old registrant's last
   8-Ks, the merger-closing ones that land on or after the switch, are not the key's; the new registrant's are. This
   touches a few sessions around the switches of APA, AVGO, BG, BLK, CI, DIS, FOX, FOXA, JCI, WRK, XOM and XRX, most of
   them top-200 keys.
2. **The neighbour table's shares** were counted with this rule, from the filings' acceptance times and the 15:30 cut,
   not from EDGAR's filing dates (the sentence under the table says "from the filing dates", meaning the dates the
   filings count for).

Also noted by the check, with no effect on the rule: a filing accepted between 15:30 and the 15:45 decision counts for
the next session although it is public at the decision (318 filings), as the rule says; and a key's filings after its
map row ends never matter once it has left the universe.
