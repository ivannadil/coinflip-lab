# Dated corporate events in SEC filings (other than Items 2.02, 4.02 and 5.02): returns over the next 1 to 20 sessions in large US stocks

_Compiled 2026-12-04 by the literature scout. Paper trading only. These are leads, not recommendations. Re-open a source before relying on a number, and add newer evidence below with a date. I did not open `research/memory/lessons.yaml`, `research/memory/regimes/`, `research/reports/`, `research/audits/` or any backtest result._

**The question.** The lab can date every EDGAR filing of each company since October 2015 to the second (acceptance time), by form type and 8-K item. Which filings, other than earnings (2.02), restatements (4.02) and officer changes (5.02), are followed by a signed abnormal return over the next 1 to 20 sessions that a buyer acting **after** the public filing could capture? Does it hold in large firms and after 2010 or 2016? How many such events would the 200 largest US stocks have a year? Does the long side carry it?

**Graveyard check** (`STRATEGY_REGISTRY.md`). No rule in the registry trades on a filing. The nearest entries:
- **R001** (REJECTED, bank bar on ranks 201-400): D09 minus stocks that filed Items 2.02, 4.02 or 5.02 in the formation window. That used filings as an exclusion filter, not as a trade signal, and used none of the items or forms below.
- **H037** (REJECTED): owning a top-200 stock into its predicted earnings report. Earnings are outside this note.
- So nothing below is a retest of a rejected idea. I checked R001, H037, D01-D09 and H014 by reading the registry; I did not open any lesson or regime file.

**Builds on, without repeating:**
- `2026-11-30-reversal-after-news-and-sec-filings.md`: Lerman-Livnat and Ben-Rephael et al. at abstract or search-summary level; Segal-Segal; He-Plumlee (Items 2.02, 7.01 and 8.01 as voluntary disclosure); Rule 232.13 (an 8-K accepted after 5:30 p.m. is dated the next business day; one accepted 4:00-5:30 p.m. keeps that day's date); Kwon-Tang at abstract level.
- `2026-12-04-earnings-announcement-premium.md`: Heitz et al. (the 8-K week premium). Re-read here only for the 8-K part.
- `2026-12-04-insider-purchases.md`: Form 4 direction, the two-day filing rule, the filing-day reaction to purchases.
- `2026-11-29-dated-demand-in-single-stocks.md`: index events, dividends, splits.
- **Two items the 11-30 note left open are now read in full text:** which 8-K items drift after the filing (Lerman-Livnat's 2008 working paper), and the post-filing result of Ben-Rephael et al. (their August 2021 version).

**How I read sources.**
- `pdftoppm` is not installed, so the Read tool cannot render PDFs. As in the 12-04 earnings note, I sent public PDF links through a text-conversion reader (r.jina.ai) and read them through the fetch tool's summarising model. **"Full text (via reader)"** means the whole paper was converted and searched, but I saw numbers through the summariser. For Lerman-Livnat I re-read the key table rows a second time and asked for them verbatim; they matched.
- **"Abstract"** means an index or journal page (IDEAS, EconPapers, NBER, a journal or university repository, an author page).
- **"Search summary"** means search-engine text from a page I did not open: **UNVERIFIED**.
- **PRACTITIONER** marks material that is not peer-reviewed.
- **"(my arithmetic)"** and **"(my estimate, T0)"** are mine, not the sources'.

**Words used.**
- **Event date:** when the thing happened or was first announced. **Filing date:** the date EDGAR gives the filing. **Acceptance time:** the clock time EDGAR accepted it.
- **Drift:** returns after the news that continue in the direction of the first reaction. **Reversal:** returns after the news that go against it.
- **BHAR:** buy-and-hold abnormal return, the stock's compounded return minus a benchmark's.
- **VW / EW:** value-weighted / equal-weighted.
- **Furnished:** an 8-K item that does not carry "filed" liability. Items 2.02 and 7.01 are furnished.
- **Top 200:** the lab's universe, the 200 most traded S&P 500 members each month.

---

## What this means (facts about the evidence, not recommendations)

1. **Almost no SEC filing type carries a documented signed return after the filing, in large US stocks, after 2010.**
   - The one post-2010 study built on 8-K filing dates (Ben-Rephael, Da, Easton, Israelsen; Russell 3000, February 2010 to December 2018) finds more price discovery between the event and the filing than at the filing, and calls post-filing returns small.
   - Prices react within seconds of a filing's public posting (Rogers, Skinner, Zechman 2017, on Form 4s). So whatever moves at the filing is gone before a buyer who acts on it.
2. **The only item-by-item table of post-filing drift is from 2005-2006 and all firm sizes** (Lerman-Livnat, working-paper version).
   - Over 30 calendar days after the filing:
     - **Item 7.01 (Regulation FD) +0.29%** (significant at 1%).
     - **8.01 (other events) −0.13%** (10%).
     - **2.03 (new debt) −0.40%** (5%).
     - **2.05 (restructuring) −1.11%** (1%).
     - **2.06 (impairments) −1.23%** (1%).
     - **1.01, 2.01 and 3.02: not significant.**
   - The drift sits in 8-Ks filed on the same day as a 10-K or 10-Q: **+0.28% (p = 0.001)**. Stand-alone 8-Ks drifted **−0.02% (p = 0.60)**.
   - The table has no size split, no t-statistics and no correction for events that cluster on the same dates. No source I opened repeats it after 2010.
3. **Where an effect is strong and peer-reviewed, it is on the short side or in small firms.**
   - Late-filing notices (NT 10-K/10-Q): about −4.9% over days 3 to 62. The median firm was worth $183 million.
   - SEC comment letters on revenue recognition: a drift of −1% to −5% over 50 days.
   - Debt filings, restructurings and impairments: negative drift in Lerman-Livnat.
   - A long-only lab can only avoid these, not trade them.
4. **The strongest long-side effect is the activist 13D, and it lives in small targets.**
   - Brav et al. (2001-2006): about 7% over days −20 to +20. About 2% lands on the filing day and the next, and the total reaches 7.2% by day +20.
   - In 1994-2011 the value-weighted return over days −10 to +10 is 2.4%. For the larger 80% of targets, returns are not significant within three months (deHaan, Larcker, McClure).
   - About half the return comes before the filing (Brav, Jiang, Kim).
   - Initial activist 13Ds against top-200 companies are rare: about 0 to 5 a year (my estimate, T0).
5. **The classic long-horizon issuer effects are gone.**
   - Long-run returns after buybacks and after equity offerings disappear for events in 2003-2012 (Fu-Huang 2016).
   - Returns after a buyback authorization arrive as steps at later events, not as drift. Between authorization and completion they are indistinguishable from zero (Bargeron-Bonaime-Thomas 2017).
   - Profits from tendering into issuer tender offers disappeared in 2000-2015 (Kadapakkam et al. 2021).
6. **The only post-2010 evidence in firms above $2 billion of a signed return after corporate news is conditional** (Kwon-Tang 2025, 2011-2018).
   - The announcement-day move partly reverses over the next 90 sessions after M&A deals (slope −0.25, t ≈ −2.3), customer news (−0.18, t ≈ −2.0) and CEO changes (−0.42, t ≈ −2.2).
   - It does not reverse after dividends, product news, expansions, write-offs, layoffs or annual meetings.
   - Positive news reverses more than negative news, which points to the short side.
   - The categories come from a news vendor and only roughly match 8-K items.
7. **The filing lags the event by a different amount for each form.**
   - 424B: by the second business day after pricing (Rule 424(b)).
   - Form 4: two business days.
   - 8-K: up to four business days.
   - 13D: up to 10 days after crossing 5%, and five business days under the October 2023 amendments.
   - Comment letters: no sooner than 20 business days after the review ends.
   - The form code alone cannot tell an equity offering from a note offering (Rule 424(b)), or a buyback from a lawsuit (Item 8.01).
8. **Funds.**
   - None found for 8-K items, conferences, offerings, late filings or comment letters.
   - Activism: LeaderShares Activist Leaders ETF (ACTV), launched October 2020. Its size and status conflict across pages ($97 million against $10 million). No since-inception comparison was found.
   - Buybacks: the buyback funds (Invesco PKW, SPDR SPYB) pick trailing share-count cuts, not announcements. SPYB reportedly closed in 2020 (search summary, UNVERIFIED).

---

## Table of all candidates

"Events a year in the top 200" are my estimates (T0). Where a rate exists, it is from Lerman-Livnat's 2005-2006 item counts divided by at most 10,914 firm-years, times 200. Section 9 shows the arithmetic.

| # | Candidate (form or item) | Filing arrives | Signed return after the filing, best evidence | Large firms; after 2010 | Long side? | Events a year in top 200 (T0) | Verdict |
|---|---|---|---|---|---|---|---|
| A | **SC 13D, activist** | Up to 10 days after crossing 5%; 5 business days from 2024 | Filing day and next ≈ +2.0%, total 7.2% by day +20, 2001-2006, average target $706M (Brav et al.) | VW [−10,+10] 2.4%; larger 80% not significant within 3 months, 1994-2011 (deHaan et al.); no post-2011 test found | Yes, but small firms | 0-5 initial | **WEAKENED** |
| B | **Item 7.01 (Reg FD: slides, investor days, conferences)** | Same day as the presentation, usually | +0.29% (30 days), +0.53% (60), +0.69% (90), 2005-2006, all sizes (Lerman-Livnat) | Investor days 2011-2022: the gain is between announcement and event; post-event week +0.23%, no t (Cabrera et al., working paper). Reversal after "hyped" conferences, 2008-2016 (Bushee-Taylor-Zhu) | In 2005-2006 only | ~350 | **CONTESTED** |
| C1 | **Item 8.01, all** | Up to 4 business days | −0.13% (30), −0.35% (60), −0.45% (90), 2005-2006 | Upbeat 8.01 text reverses within three months, 2004-2020, median firm $850M (Cao-Qin-Shu, working paper) | No | ~500 | **WEAKENED** |
| C2 | **Buyback announcements (often 8.01 or inside earnings releases)** | Same day to 4 business days | None at 1-20 days; long-run drift gone for 2003-2012 events (Fu-Huang); returns between authorization and completion ≈ 0 (Bargeron et al.) | Gone | Was long, now nothing | ~100-200 (many inside 2.02) | **DEAD** |
| C3 | **Dividend news (8.01)** | Same day to 4 business days | No reversal or drift of the announcement-day move, firms > $2B, 2011-2018 (Kwon-Tang, slope −0.05, SE 0.13) | Yes, none found | No | ~200-400 | **DEAD** |
| D | **S-3 / S-3ASR shelves, 424B takedowns (equity offerings, block sales)** | 424B by the 2nd business day after pricing | Marketed deals: a 2.5% pre-issue fall reverses within 7 days; overnight deals (75% in 2009-2014): post-offer returns "less positive", unrelated to offer size (Gustafson 2018) | Long-run SEO underperformance gone for 2003-2012 (Fu-Huang); no large-firm short-run test found | Partly (reversal is long-side) | 5-20 equity deals; thousands of 424Bs, mostly notes | **WEAKENED** |
| E | **Items 2.05 (restructuring) and 2.06 (impairments)** | Up to 4 business days | 2.05 −1.11% (30 days); 2.06 −1.23% (30), −1.95% (90), 2005-2006. Goodwill write-offs −11% over a year (pre-2003, FAJ) | Write-offs and layoffs in firms > $2B, 2011-2018: no significant reversal or drift of the announcement move (Kwon-Tang) | No (short side) | ~17 and ~10 | **WEAKENED** |
| F | **Item 2.03 (new debt)** | Up to 4 business days | −0.40% (30), −0.65% (90), 2005-2006; long-run underperformance after debt issues, 1975-1989 (Spiess-Affleck-Graves, search summary) | None found | No (short side) | ~90 | **WEAKENED** |
| G1 | **Items 1.01 (agreements) and 2.01 (completed deals), as a date** | Up to 4 business days | 1.01 +0.01% (30), +0.22% (90, 10% level); 2.01 not significant, 2005-2006 | M&A closing: none, 2011-2018 | No | ~200-640 and ~45 | **DEAD** |
| G2 | **Reversal of the announcement-day move after M&A deals, customer news, CEO changes** | — (news date) | Slopes −0.25, −0.18, −0.42 over 90 sessions; long-short +61 bp (drift categories) and −111 bp (reversal categories) over 90 days, no costs (Kwon-Tang) | Firms > $2B, 2011-2018 | Mostly short (positive news reverses more) | Not countable from item codes | **CONTESTED** |
| H | **Item 3.02 (unregistered equity sales)** | Up to 4 business days | Not significant, 2005-2006 | None found; issuers are small | — | Few | **DEAD** |
| I | **Item 5.07 / DEF 14A / annual meetings** | 5.07 within 4 business days of the meeting (since 28 Feb 2010) | Annual-meeting news: no reversal or drift, firms > $2B, 2011-2018 (slope +0.19, SE 0.20); contentious meetings: gains from proxy filing to meeting (CAR 2021, numbers UNVERIFIED) | Yes for routine meetings: nothing | Pre-meeting only, contentious only | ~200 each | **DEAD** (routine) |
| J | **10-K and 10-Q filing days** | 10-K within 60 days of year end, 10-Q 40 days (large accelerated filers) | No reaction to 10-Qs filed after the earnings release; 10-K reaction only near calendar quarter-ends (Li-Ramesh 2009). Text-change effects accrue over months, with no filing-day effect (Lazy Prices) | Not tested in large firms after 2010 as a date | No | 200 + 600 | **DEAD** (as a date) |
| K | **NT 10-K / NT 10-Q (late filing)** | 1 business day after the deadline | −2.44% at [−2,+2]; then about −4.9% over days 3-62, about −13% over six months, 2000-2008 filers, median $183M (Bartov-Konchitchki) | No size split; top 200 rarely file | No (short side) | 0-2 | **ALIVE** (short side, small firms) |
| L | **SC TO-I (issuer tender offers)** | At launch | Tendering profits about 9% (1962-2001) gone in 2000-2015 (Kadapakkam et al.) | Gone | Needs tendering | 0-5 | **DEAD** |
| M | **SEC comment letters (UPLOAD / CORRESP)** | No sooner than 20 business days after the review ends | Small negative return at release, then −1% to −5% over 50 days, revenue-recognition letters (Dechow-Lawrence-Ryans 2016) | No size split; not re-tested | No (short side) | ~20-70 | **ALIVE** (one study, short side) |
| N | **Count of Form 4 filings (direction unknown)** | 2 business days after the trade | No study found | — | — | Thousands | **DEAD** (no evidence) |
| O | **Information intensity (count of 8-Ks)** | Monthly rank | High-count firms earn less: long-short 4.3% a year, four-factor alpha 4.4% a year (Zhao 2017) | Sample, weighting and size split not seen | Long the low-count firms | A monthly rank of 200 stocks, not events | **ALIVE** in sample, untested since |

---

## 1. Cross-cutting: what happens after any 8-K is filed

**1.1 Lerman, A. and J. Livnat (2010), "The new Form 8-K disclosures."** *Review of Accounting Studies* 15(4):752-778, doi [10.1007/s11142-009-9114-7](https://www.doi.org/10.1007/S11142-009-9114-7). Peer-reviewed.
- Read: the April 2008 working paper (SSRN 1126816) from the [NYU archive](https://archive.nyu.edu/bitstream/2451/27579/2/SSRN-id1126816.pdf), **full text (via reader)**, key rows re-quoted verbatim. The published version (Springer) redirected to a login; its tables were not seen. Its abstract (11-30 note) says only that "some items have significant return drifts after the SEC filings".
- Question: are the new and old 8-K items informative after the August 2004 rule, at the event date, at the filing date and afterwards?
- Data: all 8-K, 10-K and 10-Q filings 1994-2007 (346,646 8-K instances). Detailed sample 2005-2006: 127,273 observations, 5,457 firms. Firm values: lower quartile about $110 million, upper quartile about $1.5 billion; the authors say the sample tilts to smaller firms. **No size split.**
- Returns: BHAR minus a value-weighted portfolio matched on size and book-to-market (2 × 3). Three-day windows around the event date and the filing date. **Drift windows start one day after the filing date and run 30, 60 or 90 calendar days.** Significance stars only (* 10%, ** 5%, *** 1%); no t-statistics. The paper does not address events that cluster on the same dates. Gross; no costs.
- Drift after the filing, by item (30 / 60 / 90 calendar days):

| Item | Count | 30 days | 60 days | 90 days |
|---|---|---|---|---|
| 1.01 Material agreement | 34,997 | +0.01% | +0.10% | +0.22%* |
| 1.02 Termination of agreement | 2,637 | −0.15% | 0.00% | −0.42% |
| 2.01 Acquisition or disposition completed | 2,508 | −0.17% | +0.13% | −0.06% |
| 2.02 Results (excluded topic; reference) | 37,704 | +0.18%*** | +0.19%** | +0.29%*** |
| 2.03 Direct financial obligation | 4,747 | −0.40%** | −0.59%** | −0.65%** |
| 2.04 Acceleration of an obligation | 361 | −1.53%* | −2.50%** | −2.04%* |
| 2.05 Exit or disposal costs | 907 | −1.11%*** | −0.97%* | −1.14% |
| 2.06 Material impairments | 532 | −1.23%*** | −1.62%** | −1.95%** |
| 3.01 Delisting notice | 2,137 | −0.54% | −0.44% | +0.27% |
| 3.02 Unregistered equity sales | 2,518 | +0.37% | +0.35% | +0.31% |
| 3.03 Changes to holders' rights | 967 | +0.71% | +1.45%* | +1.34% |
| 5.01 Change in control | 152 | −2.06%* | −3.69%** | −3.44%* |
| 5.02 Directors and officers (excluded topic; reference) | 15,056 | −0.28%*** | −0.36%** | −0.45%** |
| 5.03 Bylaw amendments | 2,720 | −0.02% | +0.17% | +0.04% |
| 7.01 Regulation FD | 19,332 | **+0.29%***** | **+0.53%***** | **+0.69%***** |
| 8.01 Other events | 28,467 | −0.13%* | −0.35%*** | −0.45%*** |
| 9.01 Exhibits | 94,153 | +0.08%** | +0.07% | +0.12%* |

- Filing-date windows (3 days, so not capturable after the filing): 7.01 +0.16%***, 8.01 +0.06%, 2.05 −1.08%***, 2.06 −1.65%***, 2.03 +0.19%**.
- **Bundling (Table 3, Panel C):** 8-Ks filed on the same day as a periodic report drifted +0.28% (30 days, p = 0.001), +0.29% (60), +0.47% (90). Stand-alone 8-Ks: −0.02% (p = 0.60), −0.01%, +0.05%. **The item drifts are not split by bundling**, so part of the 7.01 drift may come from filings made with a 10-Q or 10-K (my inference).
- Nearly 95% of filings came within four business days of the event.
- Limits: two years; small-firm tilt; stars without t-statistics; possible same-date clustering. 2005-2006 was also a year when classic earnings drift still existed outside large stocks (11-30 note), which fits the +0.18% drift in Item 2.02 here (my inference).

**1.2 Ben-Rephael, A., Z. Da, P. Easton and R. D. Israelsen (2022), "Who Pays Attention to SEC Form 8-K?"** *The Accounting Review* 97:59-88 (citation as confirmed on Zhi Da's page by the 11-30 note). Peer-reviewed.
- Read: the [August 20, 2021 version](https://www3.nd.edu/~zda/8k.pdf), **full text (via reader)**. This settles the 11-30 note's open question for this version (below).
- Data: February 2010 to December 2018. Russell 3000. 114,468 single-item 8-Ks (2,108 firms) plus 32,638 multi-item filings. Bloomberg attention for institutions; Google search for retail. Six main items: 1.01, 2.02, 5.02, 5.07, 7.01, 8.01.
- Event date = the date the 8-K reports for the event; filing date = the EDGAR date; the gap is in business days.
- Findings:
  - "For most item types and filing gaps, there is more price discovery in the pre-filing period than in the filing period." For Item 7.01 with a three-day gap, the pre-filing average move is 2.92% against 0.93% in the filing period. These are magnitudes as I read them; the sign convention of that panel was not clear through the reader, so I do not report its post-filing column.
  - Item 7.01 has the strongest institutional attention before the filing.
  - The authors call post-filing returns small.
  - **Filing-day moves that come with abnormal retail attention partly reverse:** about 24.5% of the filing-day return by day 4 (|t| = 3.19), peaking at about 28% around days 7-8 (|t| = 3.38). When institutions pay attention, there is "neither under- nor overreaction".
  - Retail trading follows the filing-day move until about day 6. Institutions trade against it.
  - Their reading: the filing "may have little direct informational benefit, particularly to retail investors", and it "may serve as a coordination device for uninformed retail trading".
- No size split in what I read. No costs.
- Bearing on this note: a buyer acting after the filing finds most of the move already done. The one post-filing pattern is a partial reversal of the filing-day move when retail attention spikes. The lab has no retail-attention measure.

**1.3 Segal, B. and D. Segal (2016), "Are managers strategic in reporting non-earnings news? Evidence on timing and news bundling."** *RAST* 21(4):1203-1244, doi 10.1007/s11142-016-9366-y. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/spr/reaccs/v21y2016i4d10.1007_s11142-016-9366-y.html), abstract.
- Non-earnings 8-Ks, 2005-2013. Managers release negative news after hours and bundle news. The market reaction shows "no evidence of investor inattention, consistent with market efficiency." No sizes on the page.

**1.4 Chava, S. and N. Paradkar (2024), "December doldrums, investor distraction, and the stock market reaction to unscheduled news events."** *Journal of Financial Markets* 71, doi 10.1016/j.finmar.2024.100928. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/finmar/v71y2024ics1386418124000466.html), abstract; the [2018 AEA draft](https://topcat.aeaweb.org/conference/2018/preliminary/paper/D96Bs9KR), full text (via reader).
- January 1996 to December 2015. About 686,627 8-Ks with valid price responses.
- The immediate absolute reaction (CAR[−1,+1]) to 8-Ks is weaker in December: 4.46% against 4.65% (t = −7.51); −0.52 in a regression (t = −18.93), about 11% weaker.
- The draft reports a partial later correction over days +2 to +61 using a sentiment slope (December interaction 0.16, t = 1.74, 10% level). No signed post-filing return for an unconditional rule.
- Prominent firms are less affected (abstract). The draft's infrequent-filer table points the other way; the text notes the conflict.

**1.5 Ma, P. (2013), "Information or Spin? Evidence from Language Differences Between 8-Ks and Press Releases."** Job-market paper (Stanford), not peer-reviewed; no publication found. [PDF](https://www.kellogg.northwestern.edu/departments/accounting/~/media/A837B707B265452AA222593F230B5D2B.ashx), full text (via reader, first 100,000 of 156,765 characters).
- June 1996 to December 2011. Non-earnings 8-Ks (2.02 and same-day periodic reports excluded). Drift CAR[2,20] trading days, size-B/M matched.
- One standard deviation more positive words in a press release issued **before** the 8-K: about −20 bp drift over days 2-20. Simultaneous press releases: no drift. No t-statistics seen.
- It needs text; the lab has only form and item codes.

**1.6 Rogers, J. L., D. J. Skinner and S. L. C. Zechman (2017), "Run EDGAR Run: SEC Dissemination in a High-Frequency World."** *Journal of Accounting Research* 55(2):459-505, doi 10.1111/1475-679X.12167. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/joares/v55y2017i2p459-505.html), abstract.
- Form 4 filings: paying feed subscribers saw most filings before EDGAR posted them. Prices, volume and spreads began to move about 30 seconds before public posting. The SEC then removed the feed's advantage.
- Meaning for this note: a filing's own price move happens within seconds of posting. A buyer who acts after the filing gets only what follows.

**1.7 Heitz, A. R., G. Narayanamoorthy and M. Zekhnini (2020), "The Disappearing Earnings Announcement Premium."** Working paper, not peer-reviewed. [IIMB copy](https://www.iimb.ac.in/ARC2020/Papers/The_Disappearing_Earnings_Announcement_Premium.pdf), full text (via reader, 100,000 of 124,000 characters; re-read for the 8-K part).
- After 2004, weeks with an 8-K earn 31.9 bp (excess return, t = 5.38) or 19 bp (Fama-French-adjusted, t = 2.88) more than before 2004. That is a change, not a level. The table header says "quarterly returns" while the text says weekly.
- Weekly windows only; no daily timing, no size split, no item split. Earnings 8-Ks are not clearly excluded. So it cannot say whether a buyer after the filing earns anything.

**1.8 Lee, H., M. Surdeanu, B. MacCartney and D. Jurafsky (2014), "On the Importance of Text Analysis for Stock Price Prediction."** LREC 2014, pp. 1170-1175 (peer-reviewed conference). [PDF](http://www.lrec-conf.org/proceedings/lrec2014/pdf/1065_Paper.pdf), full text (via reader).
- 8-Ks of S&P 500 firms, 2002-2012 (test set 2011-2012). Label: the price change across the report against the S&P 500, beyond ±1%.
- Text raises next-day accuracy from 50.1% to 54.4% (ensemble 55.5%). The gain shrinks from 4.3 points at one day to 1.3 points at five days.
- The label **includes the reaction to the filing itself**, so this is not a post-filing return. It needs text.

---

## 2. Candidate A: activist Schedule 13D filings (most effort)

**A1. Brav, A., W. Jiang, F. Partnoy and R. Thomas (2008), "Hedge Fund Activism, Corporate Governance, and Firm Performance."** *Journal of Finance* 63(4):1729-1775, doi 10.1111/j.1540-6261.2008.01373.x. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/jfinan/v63y2008i4p1729-1775.html), abstract; the [Harvard-hosted final version](https://corpgov.law.harvard.edu/wp-content/uploads/2008/03/hedge_fund_activism-final.pdf), full text (via reader, first 100,000 of 145,058 characters).
- Data: 2001-2006. 236 activist funds, 1,059 fund-target events, 882 targets. Average target value **$706 million**.
- Returns: in excess of the value-weighted CRSP index; market-model abnormal returns in one table. No costs.
- Path around the 13D filing date:
  - Run-up of about **3.2% from day −10 to day −1**.
  - The filing day and the next: about **+2.0%**.
  - "Afterwards the abnormal return keeps trending up to a total of 7.2% in 20 days." The window over which the 7.2% is counted is not stated in what I read, so the part after day +1 cannot be read off exactly.
  - Days −20 to +20: 7% to 8% on average; the median is 4.6%, and 62% of events are positive.
  - No t-statistics for these windows in the text.
- No reversal in the following year.
- **Size:** value-weighted calendar-time alphas are "much smaller and insignificant" (1.62% in the event month). The authors: "the larger firms in the sample do not receive as favorable a response from the market." Large caps are underrepresented.
- Filing date against event date: where they coincide (246 events), days −20 to +20 average 8.4% (median 5.6%). The pre-filing volume spike fits the 10-day window after crossing 5%.
- Mechanism claimed: activists add value through monitoring and changes (payouts, operations, CEO turnover).

**A2. Brav, A., W. Jiang and H. Kim (2015), "Recent advances in research on hedge fund activism: Value creation and identification."** *Annual Review of Financial Economics* 7. Peer-reviewed review. [Columbia copy](https://business.columbia.edu/sites/default/files-efs/pubfiles/19209/Jiang_activism_review.pdf), full text (via reader).
- 1994-2011, 2,624 events. Days −20 to +20: **about 5%**. "Half of this abnormal return takes place in the few days leading up to filing." Longer windows after the filing: "roughly zero", not negative.
- By year: almost 14% in 2001, under 2% in 2007-2008, 8% in 2009 (counter-cyclical). They link the decline to more activists competing.
- No size split.

**A3. deHaan, E., D. Larcker and C. McClure, "Long-term economic consequences of hedge fund activist interventions."** Published in *RAST* 24(2):536-569 (2019) per a search listing of its IDEAS record (not opened). Read: the [31 December 2018 working paper](https://www.law.nyu.edu/sites/default/files/McClure_Long-term%20economic%20consequences%20of%20hedge%20fund%20activist%20interventions_2.18.2019_0.pdf), full text (via reader).
- 1994-2011, 1,964 interventions with Schedule 13D. BHAR minus a matched size, book-to-market and momentum portfolio; bootstrap significance.
- Days −10 to +10: **EW 5.4%, VW 2.4%** (both significant).
- Months −1 to +12: EW 6.8% (significant), **VW 1.8% (not significant)**. Months −1 to +24: EW 5.9%, VW 1.9% (not significant).
- The smallest 20% of targets average **$22 million** and earn 36% over two years. **The larger 80%: 4.4% in the short window, "no longer significantly positive within just three months", −1.6% over two years.**
- Gains concentrate in targets later acquired.

**A4. Rule change.** [SEC press release 2023-219](https://www.sec.gov/news/press-release/2023-219) (10 October 2023, primary): the initial Schedule 13D deadline fell from 10 days to **five business days**; amendments are due in two business days; effective 90 days after Federal Register publication. The exact effective date (5 February 2024 in a search summary) is UNVERIFIED here. A 2024 paper (Buchheit, Riley, Stone, *Journal of Financial Reporting and Accounting*) argues the change cuts activists' gains from delaying the filing (search summary, UNVERIFIED).

**A5. Fund.** LeaderShares Activist Leaders ETF (ACTV), launched 26-27 October 2020, picks stocks from Schedule 13D filings of selected activists; 0.75% expense ratio. Pages conflict: [composer.trade](https://www.composer.trade/etf/ACTV) shows about $97.3 million; [Investing.com](https://www.investing.com/etfs/actv) shows total assets of $10.15 million, 1-year +0.87% and 3-year +9.2% with no as-of year. A search summary says its top holdings were S&P 500 ETFs. PRACTITIONER; **no since-inception comparison with the S&P 500 found.**

**Large firms and after 2010.** No source tests the activist 13D in S&P 500 targets after 2011. In the older samples the large-firm response is weaker and value-weighted results are insignificant.

**Events in the top 200 (my estimate, T0):** 0 to 5 initial activist 13Ds a year. Activists in mega-caps usually stay below 5%. Many 13D or 13D/A filings in large firms come from founders, strategic holders or other companies, not activists. The lab's index shows the form, not the filer's intent.

**Long side:** yes in principle. The capturable part after the filing is a few percent at most, in small targets, in 2001-2006.

**Verdict: WEAKENED.** A strong, replicated long-side effect, but concentrated in small targets. Half or more of it comes before the filing. For the larger 80% of targets it is not significant within three months, and there is almost no event flow in the top 200.

---

## 3. Candidate B: Item 7.01 (Regulation FD), investor conferences and investor days (most effort)

**B1. Lerman-Livnat (1.1):** +0.29%*** over 30 calendar days after the filing, +0.53%*** at 60, +0.69%*** at 90; 19,332 items; 2005-2006; all sizes; not split by bundling with periodic reports.

**B2. Bushee, B. J., M. J. Jung and G. S. Miller (2011), "Conference Presentations and the Disclosure Milieu."** *Journal of Accounting Research* 49(5):1163-1192, doi 10.1111/j.1475-679X.2011.00426.x. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/bla/joares/v49y2011i5p1163-1192.html), abstract.
- "The average abnormal stock return and volume reactions to presentations are positive", with "negative median reactions". Conference sponsor, location, size and industry focus explain the reaction. Sample years and sizes not on the page.

**B3. Bushee, B., D. Taylor and C. Zhu (2023), "The Dark Side of Investor Conferences: Evidence of Managerial Opportunism."** *The Accounting Review* 98(4), doi 10.2308/TAR-2020-0624. Peer-reviewed. Citation from [Bushee's Wharton profile](https://faculty.wharton.upenn.edu/profile/bushee). Content from the authors' [CLS Blue Sky post (20 January 2021)](https://clsbluesky.law.columbia.edu/2021/01/20/the-dark-side-of-investor-conferences/) and [Knowledge at Wharton](https://knowledge.wharton.upenn.edu/article/how-company-managers-use-investor-conferences-to-hype-their-stocks/) (secondary).
- 2008-2016; more than 122,000 presentations by about 5,400 firms.
- Firms issue more disclosure in the 10 days before a conference. Where insiders sell in those 10 days, pre-conference disclosures raise prices by **about 1%**, against −0.13% where they do not sell.
- Where positive pre-conference disclosure and insider selling coincide: "large positive market-adjusted returns prior to the conference and significantly negative returns after", over up to six months. Magnitudes not on the pages I opened.
- Conferences are usually not covered by trading blackouts.

**B4. Cabrera, G., O. Kolokolova and S. S. Zhang (revision of 17 December 2025), "Save The Date: Analyst/Investor Days as a Trading Signal."** Working paper, not peer-reviewed (FoFI 2026). [PDF](https://wp.lancs.ac.uk/fofi2026/files/2026/03/FoFI-2026-079-Olga-Kolokolova.pdf), full text (via reader, 100,000 of 127,988 characters).
- 2011 Q1 to 2022 Q4, US-listed firms without utilities and financials. 3,061 investor-day transcripts from 1,242 firms (Capital IQ). No size split; hosts are larger on average.
- BHAR against matched non-hosts (Table 3):
  - Announcement [t0, t0+3]: 1.146%.
  - **From announcement to the day before the event: 3.703%.**
  - **The week after the event: 0.233%.**
  - No t-statistics on these averages.
- "Hyped" days (a voluntary 8-K plus net insider selling before the event): pre-event 7.559%, post-event week −0.027%. Non-hyped: post-event week 0.315%.
- A long-short (hosts minus matched non-hosts) earns a daily alpha of 0.089% (t = 3.31), and 0.078% after 14 bp costs and short-borrowing fees.
- Event dates come from transcripts. The paper uses 8-K Items 2.02, 7.01 and 8.01 only to flag voluntary disclosure.
- **For a buyer after a 7.01 filing on the event day, the measured window is the post-event week: +0.23%, no t.**

**B5. Green, T. C., R. Jame, S. Markov and M. Subasi (2014), "Broker-hosted investor conferences."** *Journal of Accounting and Economics* 58(1):142-166, doi 10.1016/j.jacceco.2014.06.005. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/eee/jaecon/v58y2014i1p142-166.html), abstract.
- The abstract is about who attends and what follows, not stock returns. Hosting brokers' commission share rises 0.61% in the conference week. Attending firms gain about 0.34 analysts, a 6% lower bid-ask spread and a 0.03 higher Tobin's q the next year.
- A search summary attributes to the same team 2,749 conferences by 107 brokers and larger two-day reactions to hosts' recommendation changes (about ±1.1%). That is an analyst-recommendation effect, not a filing effect (UNVERIFIED).

**B6. Kirk, M. and S. Markov (2016), "Come on Over: Analyst/Investor Days as a Disclosure Medium."** *The Accounting Review* 91(6):1725-1750, doi 10.2308/accr-51418. Peer-reviewed. **Search summary only (UNVERIFIED):** 2004-2013, 3,802 investor days by 1,692 firms. Three-day **absolute** abnormal return up about 29% (unsigned).

**Large firms and after 2010.** No source tests Item 7.01 filings in large firms after 2010. The post-2010 studies of conferences and investor days put the gain before the event, or find reversal after "hyped" events.

**Events in the top 200 (my estimate, T0):** about 350 Item 7.01 items a year at the 2005-2006 rate (1.8 per firm-year). Large firms present at many conferences but often webcast instead of filing, so the true count could be 200-800. The item code does not say whether a filing is an investor-day deck, a conference deck, a press release or an earnings attachment.

**Long side:** yes in the 2005-2006 table, but a buyer after the event-day filing sees +0.23% a week in 2011-2022 (no t), and reversals after hyped events.

**Verdict: CONTESTED.** The positive 30-90-day drift after 7.01 filings is from a two-year, small-tilted, possibly bundled sample. Newer work puts the gain between announcement and event, and finds reversal after hyped conferences.

---

## 4. Candidate C: Item 8.01, buyback and dividend announcements

**C1. Item 8.01 in general.**
- Lerman-Livnat (1.1): −0.13%* at 30 days, −0.35%*** at 60, −0.45%*** at 90 (2005-2006). Ben-Rephael et al. (1.2): post-filing returns small (2010-2018).
- **Cao, S., Z. Qin and T. Shu (April 2024), "A Game of Disclosing 'Other Events': Insights for Retail Investors."** Working paper, not peer-reviewed. [PDF](https://haslam.utk.edu/wp-content/uploads/2024/04/Tao-8K_Manipulation_04_22_2024.pdf), full text (via reader, 100,000 of 120,264 characters).
  - 8-Ks August 2004 to August 2020; 114,953 with Item 8.01. Median firm value about $850 million. Carhart BHAR [0,+3] and [+4,+63].
  - One standard deviation more positive 8.01 sentiment: about +0.19% at [0,+3] (t = 3.77), then a coefficient of −22.70 at [+4,+63] (t = −1.99). The reversal is stronger in stand-alone 8.01 filings (−35.15, t = −3.23).
  - The high-minus-low sentiment spread peaks near 1.5% within four days and fully reverses within three months. Non-8.01 filings drift instead (+15.00, t = 2.07).
  - Needs text. High institutional ownership halves the initial sensitivity.
- **Verdict (C1): WEAKENED.** The unconditional drift after 8.01 was negative in 2005-2006, small after 2010, and the tone-based reversal needs text the lab does not have.

**C2. Buyback announcements.**
- **Fu, F. and S. Huang (2016), "The Persistence of Long-Run Abnormal Returns Following Stock Repurchases and Offerings."** *Management Science* 62(4):964-984, doi 10.1287/mnsc.2015.2150. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v62y2016i4p964-984.html), abstract; sample from a search summary.
  - 14,309 open-market repurchases 1984-2012 and 6,739 SEOs 1980-2012 (search summary). Positive long-run returns after buybacks, and negative after SEOs, up to 2002. **Both disappear for events in 2003-2012.**
  - Mechanism claimed: more institutional investment, lower costs, more liquidity, better governance and disclosure. Firms became less opportunistic.
- **Bargeron, L., A. Bonaime and S. Thomas (2017), "The Timing and Source of Long-Run Returns Following Repurchases."** *JFQA* 52(2):491-517. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v52y2017i02p491-517_00.html), abstract.
  - Returns between a program's authorization and its completion announcement are **indistinguishable from zero**. The long-run gains are "step functions", tied to later authorizations and takeover attempts. Sample period not on the page.
- The open-market buyback drift was always a months-to-years effect, stronger in small and value firms (Ikenberry et al. 1995; Peyer-Vermaelen 2009; neither opened here).
- **Funds (PRACTITIONER, search summaries):** Invesco BuyBack Achievers (PKW) holds firms with trailing share-count cuts, not announcements; it still trades, and two trackers disagree on whether it beat the S&P 500 over 20 years. SPDR S&P 500 Buyback ETF (SPYB) reportedly closed in June 2020 (roic.ai returned 403; **UNVERIFIED**).
- Events in the top 200 (T0): about 100-200 authorizations a year. Many large firms announce them inside the earnings release (Item 2.02), so an 8.01 count misses part of them (my inference).
- **Verdict (C2): DEAD** at 1-20 sessions in large firms. There is no drift between authorization and completion, and the long-run drift is gone for 2003-2012 events.

**C3. Dividend news.**
- Kwon-Tang (7.1): Dividend category, firms above $2 billion, 2011-2018: slope −0.05 (SE 0.13). The announcement-day move neither reverses nor drifts over 90 sessions.
- Events in the top 200 (T0): about 200-400 dividend declarations or changes a year, if filed. Many firms announce regular dividends by press release only (my inference).
- **Verdict (C3): DEAD** as a post-filing signal in large firms after 2010 (one study).

---

## 5. Candidate D: shelf registrations and 424B takedowns (equity offerings, block sales)

**D1. Gustafson, M. T. (2018), "Price Pressure and Overnight Seasoned Equity Offerings."** *JFQA* 53(2):837-866, doi 10.1017/S0022109017001181. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/cup/jfinqa/v53y2018i02p837-866_00.html), abstract. The [Cambridge page](https://www.cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/price-pressure-and-overnight-seasoned-equity-offerings/DE87F9B6B394706A5371AABDB87B2227) shows only the abstract.
- 75% of SEOs in 2009-2014 were announced and priced overnight, against 27% in 2000-2008.
- **Non-overnight (marketed) issuers:** a pre-issue decline of about **2.5% that reverses within 7 days**. The reversal grows with offer size and after large pre-issue falls. The mechanism is pre-issue selling pressure.
- **Overnight issuers:** returns after the offering are "less positive" and unrelated to offer size or pre-issue returns. No numbers on the pages I could open.

**D2. Fu-Huang (C2):** long-run underperformance after SEOs disappears for 2003-2012 events.

**D3. Calomiris, C. W., Y. Izhakian and J. F. Zender, "Underwriter Reputation, Issuer-Underwriter Matching, and SEO Performance."** [NBER w26344](https://www.nber.org/papers/w26344) (2019, revised 2021); the NBER page lists *JFQA* (2022). Abstract. Underwriter reputation changes the immediate price impact of accelerated bookbuilt and bought deals. It gives no post-offer drift numbers.

**D4. Rule 424(b)** ([17 CFR 230.424, Cornell LII](https://www.law.cornell.edu/cfr/text/17/230.424), primary).
- Shelf takedown prospectuses (b)(2) and (b)(5), and selling-holder ones (b)(7), are due by the **second business day** after the earlier of pricing or first use.
- The paragraphs sort filings by registration mechanism, **not by equity against debt**. So a 424B code alone cannot separate a share offering from a note offering.
- Large banks file many 424B2 supplements for notes (my inference from the rule and bank practice; not counted here).

**Large firms and after 2010.** No large-firm short-run test was found. In the regime that dominates since 2009 (overnight deals, typical of large issuers), the documented post-offer return is small and unrelated to deal size.

**Events in the top 200 (my estimate, T0):** 5-20 equity offerings or registered block sales a year by top-200 issuers or their large holders. 424B filings in total: thousands a year, mostly notes.

**Long side:** the reversal is a long-side effect, but it belongs to marketed deals.

**Verdict: WEAKENED.** The 7-day reversal belongs to marketed deals, which became a minority after 2009. Overnight deals show smaller post-offer returns unrelated to size, and the form code cannot identify equity offerings.

---

## 6. Candidate E: Items 2.05 (restructuring) and 2.06 (impairments)

- **Lerman-Livnat (1.1):** 2.05 −1.11%*** at 30 days (907 items). 2.06 −1.23%*** at 30, −1.95%** at 90 (532 items). 2005-2006.
- **Hirschey, M. and V. J. Richardson (2003), "Investor Underreaction to Goodwill Write-Offs."** *Financial Analysts Journal* 59(6), doi 10.2469/faj.v59.n6.2577. Peer-reviewed practitioner journal. [CFA page](https://rpc.cfainstitute.org/en/research/financial-analysts-journal/2003/investor-underreaction-to-goodwill-write-offs), abstract. Announcement reaction −2.94% to −3.52%, then about −11.02% over one year. Sample years not on the page (pre-2003).
- **Kwon-Tang (7.1), firms above $2 billion, 2011-2018:** Writeoff slope +0.13 (SE 0.11), Downsize +0.12 (SE 0.20). There is no significant reversal or extra drift of the announcement-day move.
- **Cullinan, C. P., R. Holowczak, D. Louton and H. Saraoglu (2023), "Costs associated with exit or disposal activities: A topic modeling investigation of disclosure and market reaction."** *Intelligent Systems in Accounting, Finance and Management* 30(4):173-191, doi 10.1002/isaf.1545. [IDEAS](https://ideas.repec.org/a/wly/isacfm/v30y2023i4p173-191.html), abstract.
  - Item 2.05 mixes four kinds of event: restructuring, disposal of a line of business, plant closings, and layoffs.
  - Layoffs without a broader plan draw the most negative reaction. No post-filing numbers on the page.
- Events in the top 200 (T0): about 17 (2.05) and 10 (2.06) a year.
- **Verdict: WEAKENED.** Negative drift in 2005-2006 and in pre-2003 write-offs. No significant drift relative to the announcement move in large firms in 2011-2018, and the effect is on the short side.

## 7. Candidates F and G: Items 2.03 (new debt), 1.01 (agreements), 2.01 (completed deals), and news-category reversal

**F. Item 2.03.**
- Lerman-Livnat: −0.40%** (30 days), −0.59%** (60), −0.65%** (90), 4,747 items.
- Spiess, D. K. and J. Affleck-Graves (1999), "The long-run performance of stock returns following debt offerings", *JFE* 54(1):45-73. [IDEAS record](https://ideas.repec.org/a/eee/jfinec/v54y1999i1p45-73.html) (no abstract on the page). Content from a search summary (**UNVERIFIED**): straight and convertible debt offerings 1975-1989; substantial long-run underperformance, about −3% a year as cited by others.
- Nothing found for large firms or after 2010. Events (T0): about 90 a year; frequent issuers file more.
- **Verdict: WEAKENED.** Short side, old or two-year samples, never tested in large firms.

**G1. Items 1.01 and 2.01 as dates.**
- Lerman-Livnat: 1.01 +0.01% (30), +0.10% (60), +0.22%* (90). 2.01: −0.17%, +0.13%, −0.06%, none significant.
- Kwon-Tang M&A Closing slope +0.08 (SE 0.12).
- Events (T0): 1.01 up to about 640 a year at the 2005-2006 rate. Compensation agreements moved mostly to Item 5.02 after late-2006 rule changes, so it is fewer now (PRACTITIONER, Westenberg; section 9). 2.01: about 45.
- **Verdict: DEAD** as an unconditional post-filing signal.

**G2. Reversal of the announcement-day move after extreme news categories.**

**7.1 Kwon, S. and J. Tang (2025), "Extreme Categories and Overreaction to News."** *Review of Economic Studies*, doi 10.1093/restud/rdaf037. Peer-reviewed. Read: the [accepted manuscript on restud.com](https://www.restud.com/wp-content/uploads/2025/05/MS30769manuscript.pdf), full text (via reader).
- Data: S&P Capital IQ Key Developments, **2011-2018**, US firms worth **at least $2 billion**. 24 categories with at least 1,000 events each. Debt and equity issues and buybacks excluded. After-hours news is moved to the next session.
- Method: within each category, regress the return from the close of the news day to 90 sessions later on the news-day return. Two-way clustered errors; raw returns, with S&P 500-adjusted returns in robustness. Also 30- and 60-day windows, whose category values I did not see. No costs.
- Slopes (SE; my approximate t):

| Category | Slope | Category | Slope |
|---|---|---|---|
| CEO change | −0.42 (0.19; −2.2) | Earnings | +0.07 (0.04; 1.8) |
| M&A transaction | −0.25 (0.11; −2.3) | Guidance confirmed | +0.12 (0.04; 3.0) |
| M&A rumor | −0.26 (0.15; −1.7) | M&A closing | +0.08 (0.12; 0.7) |
| Client | −0.18 (0.09; −2.0) | Dividend | −0.05 (0.13; −0.4) |
| Alliance | −0.13 (0.23; −0.6) | Write-off | +0.13 (0.11; 1.2) |
| Expansion | −0.09 (0.10; −0.9) | Downsize | +0.12 (0.20; 0.6) |
| Product | +0.03 (0.09; 0.3) | Annual meeting | +0.19 (0.20; 0.9) |
| Board changes | −0.07 (0.08; −0.9) | Lawsuit | +0.12 (0.15; 0.8) |

- The most extreme categories reverse "up to −24%" of the news-day return (confidence interval −42% to −7%).
- **Positive news reverses more:** γ = −2.19 (SE 0.85) against −0.62 (SE 1.25) for negative news.
- A long-short sorted on news-day returns makes +61 bp over 90 days in drift categories and loses 111 bp in reversal categories. No costs.
- Mechanism claimed: investors judge news by how extreme its category can be, and overreact to news from extreme categories.
- **Verdict (G2): CONTESTED.** One peer-reviewed post-2010 study in firms above $2 billion. Single categories are only borderline significant, the horizon is 90 sessions, the reversal is mostly after positive news, and vendor categories match 8-K items only loosely.

## 8. Candidates H to O, briefly

**H. Item 3.02 (unregistered equity sales).** Lerman-Livnat: +0.37%, +0.35%, +0.31%, none significant. Issuers are mainly small. Nothing found for large firms. **DEAD.**

**I. Item 5.07, DEF 14A and annual meetings.**
- Item 5.07 applies to meetings on or after **28 February 2010** ([SEC transition interpretations](https://www.sec.gov/divisions/corpfin/guidance/pdetinterp.htm), primary). It was not in Lerman-Livnat's sample.
- Ben-Rephael et al. (1.2) include 5.07 among the six main items. Post-filing returns small.
- Kwon-Tang: Annual meeting slope +0.19 (SE 0.20).
- Brochet, F., F. Ferri and G. Miller (2021), "Investors' Perceptions of Activism via Voting: Evidence from Contentious Shareholder Meetings", *Contemporary Accounting Research*, doi 10.1111/1911-3846.12705. **Search summary only; the PDF returned 422.** Returns from the proxy filing to the meeting are positive and larger for contentious meetings, about 0.6% to 1.8% by ballot type (**UNVERIFIED**). Contentiousness needs voting data, not the form code; proxy contests have their own form types (DEFC14A, DFAN14A; my reading of EDGAR form names, not studied here).
- Events (T0): about 200 Item 5.07 filings and 200 DEF 14A filings a year.
- **DEAD** for the routine filing.

**J. 10-K and 10-Q filing days.**
- **Li, E. X. and K. Ramesh (2009), "Market Reaction Surrounding the Filing of Periodic SEC Reports."** *The Accounting Review* 84(4):1171-1208 (citation from an econbiz search listing). Content from the authors' [Harvard Law forum post](https://corpgov.law.harvard.edu/2009/04/14/market-reaction-surrounding-sec-filings/) (abstract level).
  - 22.7% of 10-Q and 16.4% of 10-K filing dates coincide with earnings news.
  - Apart from 10-Ks, periodic reports filed after the earnings release show no significant reaction. The 10-K reaction is limited to filings near calendar quarter-ends. There is also a quarter-end effect unrelated to filings.
  - Some incremental 10-K reaction after Sarbanes-Oxley.
- **You, H. and X. Zhang (2009), "Financial reporting complexity and investor underreaction to 10-K information."** *RAST* 14(4):559-586, doi 10.1007/s11142-008-9083-2. [IDEAS](https://ideas.repec.org/a/spr/reaccs/v14y2009i4d10.1007_s11142-008-9083-2.html), abstract.
  - There are abnormal volume and price moves at 10-K filing, followed by drift over 12 months, stronger for complex 10-Ks.
  - A secondary summary gives 24,269 10-Ks, 1995-2005, and says only 56% of the reaction comes around the filing for complex reports (UNVERIFIED).
- **Cohen, L., C. Malloy and Q. Nguyen (2020), "Lazy Prices."** *Journal of Finance* 75(3):1371-1415, doi 10.1111/jofi.12885 (citation from search listings). Content from the [NBER Digest, November 2018](https://www.nber.org/digest/nov18/are-investors-inattentive-sec-mandated-corporate-reports), secondary.
  - Long "non-changers", short "changers" in 10-K and 10-Q text: 34-58 bp a month value-weighted; up to 188 bp a month for changes in the risk-factor section.
  - Returns accrue for up to 18 months. **No announcement effect.** Not related to firm size.
  - It needs text and works at monthly horizons.
- **DEAD** as a filing-date signal. The text-based versions are alive at monthly horizons, but need data the lab does not have.

**K. NT 10-K and NT 10-Q (late-filing notices).**
- **Bartov, E. and Y. Konchitchki, "SEC Filings, Regulatory Deadlines, and Capital Market Consequences."** *Accounting Horizons* (2017; venue and year from the file name and a search summary, volume not confirmed). [Authors' copy](https://faculty.haas.berkeley.edu/yaniv/files/Papers_Publications/SEC-Filings-Regulatory-Deadlines-Capital-Market-Consequences_Bartov-Konchitchki_AH.pdf), full text (via reader, 100,000 of 105,021 characters).
  - 2,115 first-time late filers, fiscal periods 2000-2008, returns through 2010. Mean firm value $1,067 million, **median $183 million**.
  - At the notice, days −2 to +2 (Fama-French-Carhart): **−2.44%** (p < 0.0001); NT 10-Q −2.93%, NT 10-K −1.96%.
  - Afterwards (the paper calls these negative; the reader dropped the signs): days 3-62 about **−4.93%**, 63-122 about −4.61%, 123-182 about −3.75% (all p < 0.001); days 183-242 not significant. Non-accounting reasons drift more than accounting ones.
  - No size split.
- Events (T0): 0-2 a year in the top 200.
- **ALIVE** in its sample, but on the short side, in small firms, and almost absent from the lab's universe.

**L. SC TO-I (issuer tender offers).**
- **Kadapakkam, P.-R., H. Zhang and S. Yildirim (2021), "A reexamination of the tendering profit anomaly."** *Review of Quantitative Finance and Accounting* 56(4):1475-1501, doi 10.1007/s11156-020-00935-4. [IDEAS](https://ideas.repec.org/a/kap/rqfnac/v56y2021i4d10.1007_s11156-020-00935-4.html), abstract.
  - The tendering profits of about 9% found for 1962-1986 and 1987-2001 (Lakonishok-Vermaelen 1990; Peyer-Vermaelen 2009) **disappeared in 2000-2015** for corporate repurchase tender offers.
  - Closed-end fund offers: about 0.5%, not significant after costs.
- The trade requires tendering shares, which a price-only paper lab cannot do. Events (T0): 0-5 a year.
- **DEAD.**

**M. SEC comment letters (UPLOAD / CORRESP).**
- **Dechow, P. M., A. Lawrence and J. Ryans (2016), "SEC Comment Letters and Insider Sales."** *The Accounting Review* 91(2):401-439, doi 10.2308/accr-51232. Peer-reviewed. [LBS repository record](https://lbsresearch.london.edu/id/eprint/558), abstract.
  - Insider selling is abnormally high before letters on revenue recognition become public; about three times normal in firms with high short interest.
  - A small negative return at release, then a **negative drift of 1 to 5 percent over the next 50 days**, stronger after larger insider sales.
  - Letters are rarely downloaded in the days after release.
  - Sample period not on the page.
- Release timing: the SEC makes letters and responses public "no sooner than 20 business days" after the review ends. Each reporting company is reviewed "at least once every three years" ([SEC filing review page](https://www.sec.gov/divisions/corpfin/cffilingreview), primary).
- The effect needs the letter's topic, not just the form code. Events (T0): about 67 reviews a year in the top 200, not all producing letters, so roughly 20-70 releases.
- **ALIVE** in one study, short side only, not re-tested.

**N. Count of Form 4 filings (direction unknown).**
- No study found of a direction-free Form 4 count (one search).
- The insider note (12-04) has the information in purchases, which a count cannot see. Rogers et al. (1.6) show Form 4 news is priced within seconds of posting.
- Events: thousands a year in the top 200 (T0).
- **DEAD** (no evidence).

**O. Information intensity (the number of 8-Ks a firm files).**
- **Zhao, X. (2017), "Does Information Intensity Matter for Stock Returns? Evidence from Form 8-K Filings."** *Management Science* 63(5):1382-1404, doi 10.1287/mnsc.2015.2408. Peer-reviewed. [IDEAS](https://ideas.repec.org/a/inm/ormnsc/v63y2017i5p1382-1404.html), abstract. The INFORMS and SSRN pages were behind bot checks.
  - Firms filing more 8-Ks earn **lower** future returns and have lower future volatility.
  - Long-short **4.3% a year**; Fama-French three-factor plus momentum alpha **4.4% a year**. Strongest at low intensity and high prior volatility.
  - Mechanism claimed: learning under incomplete information; estimation risk.
  - **Sample period, weighting, holding period and size split: not seen.** IDEAS lists 15 citing works, none a replication.
- Heitz et al. (1.7) show a premium in 8-K weeks after 2004, a different, weekly measure.
- **ALIVE** in sample, untested since publication. It is a monthly ranking, not an event, and among large firms the 8-K count may track industry, such as frequent debt issuers (my inference).

---

## 9. Events a year in the top 200 (my arithmetic and estimates, T0)

- **Per-company 8-K rate (PRACTITIONER).** WilmerHale's David Westenberg, via [TheCorporateCounsel.net, 10 August 2018](https://www.thecorporatecounsel.net/blog/2018/08/form-8-k-filings-goin-down-down-down.html): an "unscientific sampling" of companies of various sizes.
  - Median 8-Ks per company-year: 2.67 in 2000-2002, **13.33 in 2005-2007** (57 companies), **11.95 in 2008-2016** (38 companies).
  - Counts include furnished 2.02 and 7.01 filings. The fall after 2007 is credited to late-2006 compensation-disclosure changes.
  - At about 12 to 20 a year for large firms, the top 200 file about **2,400-4,000 8-Ks a year** (my estimate).
- **Item rates** from Lerman-Livnat's 2005-2006 counts divided by at most 10,914 firm-years (5,457 firms × 2; my arithmetic, so rates are lower bounds for the average firm), times 200:
  - 1.01: 3.2 → about 640 (fewer since 2006).
  - 8.01: 2.6 → about 520.
  - 7.01: 1.8 → about 350.
  - 2.03: 0.43 → about 90.
  - 2.01: 0.23 → about 45.
  - 3.02: 0.23 → about 45 (far fewer in large firms).
  - 2.05: 0.08 → about 17.
  - 2.06: 0.05 → about 10.
- **Other forms (T0):**
  - 10-K 200; 10-Q 600; DEF 14A about 200; Item 5.07 about 200.
  - Initial activist 13D 0-5.
  - Equity 424B deals 5-20.
  - NT notices 0-2.
  - SC TO-I 0-5.
  - Comment-letter releases 20-70.
  - Form 4s in the thousands.
- **What the counts cannot show:** the item or form code does not say what the filing contains (equity or notes in a 424B; buyback, dividend, lawsuit or financing in 8.01; investor-day deck or earnings attachment in 7.01).

## 10. Own sample, after the sample, after publication, funds

| Effect | Paper's own sample | After the sample | After publication or since 2010 | Fund launched and what became of it |
|---|---|---|---|---|
| Item-level 8-K drift | 2005-2006 (Lerman-Livnat, WP 2008, published 2010) | Non-earnings 8-Ks 2005-2013: no inattention (Segal-Segal) | 2010-2018: post-filing returns small; filing-day moves partly reverse with retail attention (Ben-Rephael et al.) | None found |
| Activist 13D | 2001-2006 (Brav et al.) | 1994-2011: about 5%, half before the filing (Brav-Jiang-Kim); larger 80% not significant within 3 months (deHaan et al.) | No post-2011 large-firm test found; filing window cut to 5 business days (2023 rule) | ACTV (Oct 2020): size and status conflict across pages; no comparison found |
| Conferences / investor days (7.01) | Mean positive, median negative (Bushee-Jung-Miller) | 2008-2016: reversal after hyped conferences (Bushee-Taylor-Zhu) | 2011-2022: gain before the event; post-event week +0.23% (Cabrera et al., WP) | None found |
| Buyback drift | 1984-2002 positive (Fu-Huang) | **Gone for 2003-2012** | Step functions, no drift (Bargeron et al. 2017) | PKW (trailing buybacks, still trading); SPYB closed 2020 (UNVERIFIED) |
| SEO post-issue return | 2000-2014 (Gustafson) | Long-run SEO underperformance gone 2003-2012 (Fu-Huang) | Overnight deals dominate after 2009 | None found |
| Restructuring / impairment drift | Pre-2003 write-offs; 2005-2006 items | — | 2011-2018, > $2B: no significant drift or reversal (Kwon-Tang) | None found |
| News-category reversal | 2011-2018, > $2B (Kwon-Tang) | — | Published 2025; no re-test | None found |
| Late-filing notices | 2000-2008 filers (Bartov-Konchitchki) | — | Not re-tested | None found |
| Tendering profits | 1962-2001 | **Gone 2000-2015** (Kadapakkam et al.) | — | None found |
| Comment letters | Years not on the page (Dechow et al. 2016) | — | Not re-tested | None found |
| Periodic filings as dates | 1990s-2000s (Li-Ramesh; You-Zhang 1995-2005) | Text-change returns 1995-2014 (Lazy Prices) | No large-firm date test after 2010 | None found |
| Information intensity | Not seen (Zhao 2017) | — | No replication among 15 citing works | None found |

## 11. State variables named by the literature

| Variable | Direction | Sources | Can the lab measure it? |
|---|---|---|---|
| 8-K filed on the same day as a 10-K or 10-Q | Post-filing drift +0.28% at 30 days against −0.02% for stand-alone 8-Ks (2005-2006) | Lerman-Livnat | Yes (form types by date) |
| Gap between event and filing; attention before the filing | Most price discovery before the filing, more with institutional attention | Ben-Rephael et al. | Gap: partly (the 8-K states the event date in its text, not in the index). Attention: no |
| Retail attention at the filing | Filing-day move partly reverses (about 28% by days 7-8) | Ben-Rephael et al. | No |
| December | Weaker immediate reaction to 8-Ks, partly corrected later; less so for prominent firms | Chava-Paradkar | Yes |
| Press release before the 8-K, and its tone | Positive tone → negative drift (about −20 bp per SD) | Ma 2013 | No (needs text) |
| Tone of 8.01 text | Upbeat 8.01 reverses within three months | Cao-Qin-Shu | No |
| Extremeness of the news category; sign of the news | Extreme categories and positive news reverse more | Kwon-Tang | Partly (item code is a rough category); sign yes |
| Insider selling before a conference or investor day | Run-up, then reversal | Bushee-Taylor-Zhu; Cabrera et al. | Partly (Form 4s, if parsed for direction) |
| Firm size | Activism, conference and late-filing effects concentrate in small firms | Brav et al.; deHaan et al.; Bartov-Konchitchki | Yes |
| Offer type (overnight against marketed) | Reversal after marketed deals only | Gustafson | Partly (timing of 424B and the open gap; my inference) |
| Market era | Buyback, SEO and tendering effects gone after about 2003; activism returns counter-cyclical | Fu-Huang; Kadapakkam et al.; Brav-Jiang-Kim | Fixed for the lab's period |
| Reason for and length of a late filing | Non-accounting reasons and longer delays fall more | Bartov-Konchitchki | Partly (NT form; reason needs text) |
| Comment-letter topic; insider sales before release | Revenue recognition and larger insider sales → more negative drift | Dechow et al. | Topic: no. Insider sales: partly |
| 13D filing window | 10 days → 5 business days from 2024 | SEC 2023-219 | Yes (date) |
| Prior volatility; level of 8-K intensity | Intensity effect strongest at low intensity and high prior volatility | Zhao | Yes |
| 10-K complexity; quarter-end filing | More drift for complex 10-Ks; 10-K reaction only near quarter-ends | You-Zhang; Li-Ramesh | Quarter-end yes; complexity needs text (file size is a proxy, my inference) |

## 12. Conflicting findings

- **Do 8-K items drift after the filing?** Yes for several items in 2005-2006 (Lerman-Livnat). Against that, no investor inattention for non-earnings 8-Ks in 2005-2013 (Segal-Segal), and small post-filing returns in 2010-2018 (Ben-Rephael et al.). A December underreaction is later partly corrected (Chava-Paradkar).
- **Item 7.01.** Positive 30-90-day drift (Lerman-Livnat) against reversal after hyped conferences (Bushee-Taylor-Zhu), a small post-event week after investor days (Cabrera et al.), and a negative median reaction to presentations (Bushee-Jung-Miller).
- **Item 8.01.** Negative unconditional drift (Lerman-Livnat) against small post-filing returns (Ben-Rephael et al.), and reversal of upbeat 8.01 tone with positive drift in other 8-Ks (Cao-Qin-Shu).
- **Activism.** No reversal and positive long-run returns (Brav et al.; Brav-Jiang-Kim) against insignificant value-weighted long-run returns and no significance for larger targets within three months (deHaan et al.).
- **Restructurings and impairments.** Negative drift (Lerman-Livnat 2005-2006; Hirschey-Richardson pre-2003) against no significant drift or reversal of the announcement move in firms above $2 billion in 2011-2018 (Kwon-Tang). The measures differ: unconditional drift against a slope on the day-0 move.
- **Buybacks.** Positive long-run drift up to 2002 against none for 2003-2012 (Fu-Huang) and "step functions" at later events (Bargeron et al.).
- **SEOs.** A 7-day reversal for marketed deals against smaller, size-unrelated post-offer returns for overnight deals (Gustafson).
- **10-K filings.** Drift after complex 10-Ks (You-Zhang) against reactions limited to quarter-end 10-Ks (Li-Ramesh), and no filing-day effect but long drift for text changes (Lazy Prices).
- **Ben-Rephael et al.'s drafts.** The 11-30 note had a 2018 draft with filing-day pressure that reverts and a 2021 draft with continuation (both search summaries). The August 2021 version I read reports a partial reversal of filing-day moves with retail attention, and retail trading (not prices) continuing in the filing-day direction until about day 6.

## 13. Could not verify, or not chased (open these before relying on them)

- **Lerman-Livnat's published tables** (Springer login). My numbers are from the April 2008 working paper; the published sample may differ (a search summary says 2005-2007).
- **Ben-Rephael et al.:** the sign convention of the pre-filing / filing / post-filing panel and its post-filing column; the published version's tables.
- **Zhao (2017):** sample period, weighting, holding period, large-firm results (INFORMS and SSRN behind bot checks).
- **Kwon-Tang:** category slopes at 30 and 60 days.
- **Cabrera et al.:** t-statistics for average BHARs; the cost table (Table A.3).
- **Bushee-Taylor-Zhu** and **Bushee-Jung-Miller:** magnitudes, windows and sample sizes from the papers.
- **Kirk-Markov:** everything (search summary).
- **Brochet-Ferri-Miller:** the 0.6-1.8% figures (search summary; PDF returned 422).
- **Gustafson:** post-offer numbers for overnight deals (full text paywalled).
- **Fu-Huang:** event counts and the short-horizon split (sample from a search summary).
- **Bargeron et al.:** sample period.
- **Dechow et al.:** sample period.
- **Hirschey-Richardson:** sample period.
- **Spiess-Affleck-Graves:** findings (IDEAS record has no abstract).
- **Lakonishok-Vermaelen (1990)** and **Peyer-Vermaelen (2009):** not opened; cited through Kadapakkam et al.'s abstract.
- **Ikenberry et al. (1995)** on buybacks: not opened.
- **deHaan et al.:** publication details (IDEAS listing seen only in search results).
- **Li-Ramesh:** sample period and sizes (the forum post has none).
- **Lazy Prices:** JF citation from search listings only.
- **Bartov-Konchitchki:** journal volume and pages.
- **ACTV:** assets, status and performance (pages conflict).
- **SPYB:** closure dates (roic.ai 403). **PKW:** performance against the S&P 500 (search summaries disagree).
- **The exact effective date of the 13D amendments** (5 February 2024 per a search summary).
- **Buchheit-Riley-Stone (2024)** on the 13D window: search summary only.
- **Not chased:**
  - Griffin (2003) on 10-K and 10-Q EDGAR filings.
  - Li and Yermack (NBER w19991, "Evasive Shareholder Meetings"; a search summary gives −3.7% after distant meetings).
  - Accelerated share repurchases (Bargeron-Kulchania-Thomas 2011).
  - Michaely-Thaler-Womack (1995) on dividend initiations.
  - PIPE studies for Item 3.02.
  - Any count of S&P 500 8-Ks by item after 2010 (the lab can count its own index; I did not open lab data).
