# Coin-Flip Lab: the weekend's second stock batch (5 December 2026)

Everything here is paper trading: pretend money, real prices. Nothing in this lab can place a real order. This is
research for learning, not investment advice.

This batch ran on Friday evening, 4 December, after your "Yes, this weekend" (about 6:15 pm). The task was up to four
new stock ideas, tested through the stock pass rules that went live that evening, stopping before any one-time final
test. It started at 6:22 pm and finished the same evening.

## The short version

- **No new idea was written up as a card, so nothing was tested.** The research ledger did not change: 214 counted
  trials and 8 final looks, as before.
- **Why.** Three literature searches looked for stock effects that hold up in published work after the authors' own
  years, give many separate bets in the lab's 200 stocks, are cheap to trade, and are not a repeat of a rejected
  idea. None of the three topics produced an idea that meets even the first two.
- **Testing a weak idea anyway is not free.** Every test raises the bar for every later idea, because one of the pass
  rules (G9) corrects for the number of tries. An idea with little published support is also likely to fail. So
  zero cards was the honest choice, and the week's count stays at two of six (R001 and H037).
- **H037's "ten sessions before the report" version was not carded either.** On the same years it would score the
  same t of 2.30, below the 3 that an idea noticed in data must reach. It would fail by construction.
- **What this shows.** For the stocks the lab has, the binding limit is the number of years: five or six before 2022.
  "Toward a proven rule" below puts numbers on that.

## What was read

**The lab's own record first.** `CLAUDE.md`, the status file, the last two weeks of the research log, the registry,
last Friday's write-up and its "Toward a proven rule", the stock pass rules (`research/drafts/stock-gates/SPEC.md` and
`APPROVED.md`), H037's card and result, the single-stock notes of 29 November and 4 December, and the sprint
checklist. The lab's memory had nothing on buybacks or blackout windows. Ideas checked by id: H003, H004, H007, H009,
H014, H031, H037, R001 and D01 to D09.

**Three new notes** (`research/papers/2026-12-05-*`). Each was written by the literature scout after reading the
list of rejected ideas. Every source was opened, or is marked unverified.

1. **Trading windows after earnings reports** (`buyback-and-insider-windows-after-earnings.md`). Verdict:
   **CONTESTED.**
   - Companies stop buying back their own stock in the weeks before a report (the "blackout") and start again after
     it. They buy more than twice as much in months that are mostly open window (Dittmann and others, 2025; US,
     2006 to 2019). But the two tests of returns found no difference. Heavy buyers in the S&P 500 earned about 0.18% a
     month both before and after reporting months (State Street, 1994 to 2018). Large stocks earned 3.3% a year in
     open windows against 3.2% in blackouts (O'Shaughnessy, 1983 to 2016).
   - Employees and insiders also sell once the window opens. One 2022 draft (Hartzmark and Solomon; all US stocks,
     2002 to 2020) found that the 5% of firms paying the most in stock fell 1.17% over the report day and the three
     days after, and about 0.92% came back over days 4 to 20. Nobody has repeated it, the published version of the paper leaves it out, and in
     large firms the selling is probably smaller. The lab also has no figures for stock pay.
2. **Month-end cash selling, stock by stock** (`month-end-cash-selling-in-the-cross-section.md`).
   - Funds raise cash before month-end by selling their losers, from nine to four sessions before the month's last
     session (Nathan, Suominen and Tasa; working paper, 1980 to 2025). The scout read the paper itself this time, not
     summaries. The losers fall about 8 bp a day in that window, about -53 bp a window for S&P 500 members. That is
     an effect for a short seller.
   - Holding past winners in the window: **DEAD**. They do no better than outside it.
   - Buying the losers when the window ends: **CONTESTED**. Last year's losers gain about 0.14% from the window's end
     to the fourth session of the new month, and give it back by the ninth. On the lab's windows, even if it were
     real, it would show a t of about 0.5 (the scout's arithmetic, over about 118 windows to November 2026; about
     0.35 on the 60 before 2022, my arithmetic).
   - Sorted on the window's own fall instead, the strong long-short result (t 4.2, 1995 to 2013) is short-term
     reversal timed to month-end: a form of the D rules, whose stocks and years are spent.
3. **Other dated SEC filings** (`dated-sec-filing-events-in-large-stocks.md`). Nothing usable.
   - No filing type other than results, restatements and officer changes (8-K items 2.02, 4.02, 5.02, read before)
     has a documented return after the filing in large US stocks since 2010. The one post-2010 study of 8-K dates
     (2010 to 2018) found most of the move comes before the filing.
   - The few leads on the buying side have 0 to 5 events a year (activist 13D filings) or evidence from 2005 and 2006
     only (Regulation FD 8-Ks).

The lab's SEC files cover all of this steadily: for its 667 companies, about 8,500 8-Ks, 1,780 quarterly reports,
590 annual reports and 42,000 insider filings (Form 4) a year from 2016 to 2021.

## Each card

None. What was considered, and why each idea stopped before a card:

| Idea | Published support | Bets on the lab's data | Why no card |
|---|---|---|---|
| Own a stock in the weeks after its report, when its buybacks restart | CONTESTED; returns never shown to differ | about 800 reports a year | no evidence that the buying moves prices |
| Buy the top stock-pay firms after the employee selling (days +4 to +20) | one unrepeated draft, all US stocks | about 40 a year (the top 5%) | not repeated; no stock-pay data; likely smaller in large firms |
| Hold last year's winners in the month-end selling window | DEAD | 12 windows a year | no edge in the evidence |
| Buy last year's losers when the window ends | CONTESTED | 12 windows a year, about 60 before 2022 | t about 0.35 before 2022 even if real |
| Buy the window's own losers when it ends | strong as long-short (t 4.2, 1995 to 2013) | 12 windows a year | a month-end form of short-term reversal (D01 to D09), whose data are spent |
| SEC filing events (8-K items, 13D, share sales, report filing days) | none after 2010 in large firms | 0 to 800 a year | no evidence after the filing |
| H037 entered ten sessions before the report | noticed in H037's own results | about 450 a year | t 2.30 on the same years, under its hurdle of 3: fails by construction |

## What died, and why

Nothing was tested, so nothing was rejected. The ledger is unchanged, and so is the registry (regenerated from it).
The ideas in the table are written down so that they are not proposed again without new evidence.

## What advanced

Nothing moved closer to a bot this weekend. Two things were learned. Three more families of stock ideas are closed for
the data the lab has. And the bar a stock idea has to clear can now be put in numbers, below.

One piece of housekeeping: the full test suite, run before the merge, found one test failing since H037's report was
committed. It read a spread table saved beside the report as if it were a report. The test was fixed; no code, rule or
result changed. All 2,321 tests pass (1 skipped).

## Toward a proven rule (updated)

**What "proven" takes for a stock idea.** It must pass the pass rules on 2016 or 2017 to 2021 (five to six years), a
clean-room audit, its one final look (2022 onward), the replication look on the S&P 500 stocks ranked 201 to 400, and
a red-team memo, and then show its record in paper trading. Your own bar, a t of 3, is stricter still.

**The bar in numbers**, from H037's own run (the only stock card tested so far; 2,829 reports over five years, a
fortieth of capital each):
- To beat 95% of its coin-flip twins, H037 needed about +1.5% a year more than the twins' average. That is about
  10 bp per report. Published estimates for S&P 500 stocks after 2010 are about 8 to 15 bp; H037 found about 2.
- The alpha gate (G8: more than a stake in the market) asked for more: about 6% a year of alpha, about 40 bp per
  report. Holding stocks through their reports makes alpha noisy, so for other rules this gate is less steep. Even so,
  it is where most stock ideas die.
- Across 204 published effects, the return left after costs in recent years is about 4 bp a month on average, and
  about 10 bp for the strongest (Chen and Velikov, 2023). With five years of data, an idea needs several times that.

| Rule | Evidence so far | What it would take |
|---|---|---|
| H004 | passed all gates to 2021; final look (2022-26) t 1.9, beat 86% of twins; red team "weakened" | about 12 bets a year: 40 paper trades take over 3 years |
| H007 | final look t 0.4; on watch | the same arithmetic, from a weaker start |
| D09 | failed its final (p 0.078) and ranks 201 to 400 (p 0.339); live record young | about 9.5 years of live data for t of 2 at its final's edge; first yearly checkpoint 2027-11-30 |
| H037 | rejected before its final (twins p 0.367) | closed for good |
| New stock ideas | none strong enough to card this weekend | the routes below |

**The routes, in order of how much they would help.**
1. **More years of stock history.** This is the biggest lever. The edge an idea needs per trade shrinks with the square
   root of the number of trades: with 2006 to 2021 instead of 2017 to 2021, it would fall by about 40%. Stock ideas
   could also meet the fund pass rules as written. One caution: older years hold stronger, older effects, so the final
   look and the replication look would matter even more. The lab knows of no free history that keeps the companies
   that later failed or left the index. University databases have it, under academic-use terms you would need to
   check. Needs: your decision, after checking those terms.
2. **Two small free SEC data sets**, each a download that needs your yes. Company figures from the SEC's XBRL files
   (shares outstanding, stock pay, buybacks), at about 1 MB per figure and quarter, so roughly 100 to 150 MB for
   2016 to 2026 (my estimate, from the one 0.9 MB file fetched on 30 November). And the SEC's insider-transaction
   files (buy or sell, and by whom), up to about 8 MB a quarter, so roughly 350 MB. With 15 GB free, both fit. They would let the lab test two contested ideas (turnover-sorted
   short-term momentum and the stock-pay selling above). Neither is strong, so I don't recommend them now.
3. **Keep D09's live record clean.** It is slow, but it's the only fresh evidence D09 can still get.
4. **Fund ideas keep their long history.** Fund rules can use 20 years and more under the pass rules as written. Their
   limit is few bets a year. The next sprint can weigh fund ideas that trade through the month.

## Next questions

- Is there a free US stock history before 2016 that keeps the failed and departed companies? One search, next sprint.
- If you check the university terms and they allow this use: how far back, and with which dates (earnings, dividends)?

## Needs you

1. **Nothing from this batch needs an answer.** There is no final-look question, because nothing was tested.
2. **If you want new ground for stock ideas, the choice is data:** longer stock history (check the terms first), or
   the two small SEC data sets above. Each download needs your yes.
3. **Carried over:** a push to GitHub (nothing was pushed), the S&P 500 member-list refresh (the list ends in August),
   disk space (15 GB free, from 17 GB on 4 December and 42 GB on 27 November), the optional gate question 00a, and
   whether to keep running D09 unproven.

The batch used about 1 point of this week's Claude allowance (7% at the end, against the stop at 50%).
