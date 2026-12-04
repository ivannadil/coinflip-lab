# Short-term momentum in high-turnover large US stocks

_Compiled 2026-12-04 by the literature scout. Paper trading only. Builds on Part 2 of `2026-11-29-what-lasts-in-single-stocks.md` and does not repeat it. I did not open `research/memory/`, `research/reports/` or any backtest result._

**Graveyard check.** No short-term momentum rule is in `STRATEGY_REGISTRY.md`. The lab's single-stock rules so far bet the other way: D01, D02, D05, D07 and D09 (buy recent losers, mostly against the sector fund) were all rejected or failed the final; R001 (D09 minus news stocks) was rejected. H026 (sector funds near 52-week highs, six-month hold) was rejected; it is a different horizon and asset. The Medhat-Schmeling result says that among the most heavily traded stocks the one-month sign is continuation, not reversal. That is a literature statement about which sign should apply in the lab's universe, not a reading of why the D-rules failed.

**How sources were read.** Every PDF (CEPR, City University repository, SSRN, Rochester) was blocked (403, bot wall) or returned unreadable binary; `pdftoppm` is not installed. **No full text was read.** The Alpha Architect summary returned 403 again. New in this note: an opened CXO Advisory summary of the 2018 working paper, with numbers.

---

## Short answer

- Paper: Medhat and Schmeling (2022), *RFS* 35(3):1480–1526. US sample July 1963 – December 2018 (published version); 1962–2016 in the 2018 draft.
- Size: high-turnover winners minus losers **about 1.31–1.37% a month** gross, t = 4.74 for the 1.37% figure (snippet of the Alpha Architect summary, UNVERIFIED). The search abstract text gives "momentum of 16% p.a." for high-turnover stocks (snippet).
- Large caps: the abstract says it is **strongest among the largest, most liquid and most covered stocks** and survives costs. **No large-cap-only number or t-statistic was on any page I could open.**
- Long side alone: **not reported** on any opened page.
- **Turn-of-month matters (new):** in the 2018 draft, dropping the last three trading days of the month from the formation return raises short-term momentum from 1.31% to 1.74% a month; using only those three days gives −0.95% (CXO, secondary).
- Post-publication: **no US test after 2018 found.** One peer-reviewed replication reproduces the US result in the original period and finds none in China (Yue, Li and Ruan 2023). One study extends the US sample to 2020 and locates the effect in winners near their 52-week high (Chen, Stivers and Sun 2024).

**Verdict: ALIVE in sample, CONTESTED out of sample** (unchanged from the 11-29 note, now with numbers). No independent US evidence after 2018, and the lab cannot build the sorting variable (turnover) from its own data.

---

## Part 1. The paper

**Medhat and Schmeling (2022), "Short-term Momentum."** *Review of Financial Studies* 35(3):1480–1526, doi 10.1093/rfs/hhab055. Peer-reviewed. CEPR DP 15857 (Feb 2021); SSRN 3150525 (April 2018).
- Opened: [EconPapers abstract](https://econpapers.repec.org/RePEc:oup:rfinst:v:35:y:2022:i:3:p:1480-1526.) (11-29 note), [CXO Advisory summary of the April 2018 draft, 30 Apr 2018](https://www.cxoadvisory.com/?p=31124) (secondary). Status: **abstract + secondary**.
- Design: dependent double sort, first on last month's share turnover, then on last month's return; value-weighted; monthly rebalance (abstract and earlier snippets; decile counts and NYSE breakpoints UNVERIFIED).
- Sample: published version, all common non-financial NYSE/AMEX/Nasdaq shares, July 1963 – Dec 2018 (snippet). 2018 draft: US July 1962 – Dec 2016, plus 22 developed markets Jan 1993 – Dec 2016 (CXO).

Numbers (all long-short, gross):

| Item | Value | Source / status |
|---|---|---|
| High-turnover winners minus losers (STMOM), published version | 1.37% a month, t = 4.74 | Alpha Architect, snippet, UNVERIFIED |
| STMOM, 2018 draft | 1.31% a month | CXO (opened) |
| Low-turnover reversal (STREV*), 2018 draft | 1.41% a month (conventional STREV 0.35%) | CXO |
| International STMOM / STREV*, 2018 draft | 1.45% / 3.01% (CXO says "annualized" for the first; likely monthly; ambiguous) | CXO |
| STMOM excluding the last 3 trading days of the formation month | 1.74% a month | CXO |
| STMOM using only the last 3 trading days | −0.95% a month | CXO |
| Persistence | outperformance lasts about 12 months after formation | CXO; abstract says "as persistent as conventional price momentum" |
| Annual magnitude | "momentum of 16% p.a." for high-turnover stocks, reversal 17% p.a. for low-turnover | search text of the SSRN/CEPR abstract, UNVERIFIED |
| Large caps | "strongest among the largest, most liquid, and most extensively covered stocks" | abstract (opened) |
| Costs | "survives transaction costs" | abstract; cost model not seen |
| Plain STREV, large caps vs small (1963–2018) | 0.84% (t = 5.45) vs 1.41% (t = 9.03); tapered after 2011; costs 1.94% a month subsume it | 11-29 note, snippet |
| Crash risk | far less than conventional momentum | Alpha Architect snippet |

- Sub-periods (CXO, from the paper's cumulative-return figure; no numbers): STMOM **did not work from the mid-1970s through the 1980s** and had a severe 1970s drawdown. STREV* has not worked since the mid-2000s even gross. So the effect has long dry spells; a ten-year window can miss it.
- Mechanism (abstract): heavily traded moves carry information that traders underreact to; thinly traded moves are liquidity noise and reverse.
- Limits: long-short only on the pages seen; sorting variable is turnover level (shares traded / shares outstanding), not abnormal volume; the US sample ends in 2018.

## Part 2. Replications and extensions

**Yue, Li and Ruan (2023), "Does short-term momentum exist in China?"** *Pacific-Basin Finance Journal* 77. Peer-reviewed. Opened: [IDEAS abstract](https://ideas.repec.org/a/eee/pacfin/v77y2023ics0927538x22002153.html) (11-29 note). A search summary of the same paper says their **US replication confirms** momentum and reversal of nearly equal size at one month (snippet; the US period is presumably the original one). China: reversal only. Status: abstract.

**Chen, Stivers and Sun (2024).** *Journal of Empirical Finance* 79. Peer-reviewed. Status: secondary (11-29 note). US 1963–2020: high-turnover winners near the 52-week high +1.51% a month, far from it −0.95%. A search abstract adds the effect holds in both high and low sentiment periods (snippet). This extends the US sample by two years only.

**Dai, Medhat, Novy-Marx and Rizova (2024)**, *FAJ*: builds on the result (lower turnover means more persistent reversal) but does not retest short-term momentum (11-29 note; snippet of the Rochester draft).

**A 2026 replication of Lee and Swaminathan ("Price Momentum and Trading Volume")**, ranking months 1996–2024: patterns keep their sign at six-month horizons but none significant; high-volume winners reverse faster later (search snippet of a replication report at dmurav.com, UNVERIFIED, not opened). Different horizon (6 months), but it is the only post-2018 US volume-and-momentum evidence I saw, and it is weak.

**Not found** (after five targeted searches): any US test of one-month, turnover-conditioned momentum on data after 2018; any large-cap-only replication; any fund built on it.

## Verdict

**ALIVE in sample (1963–2018, one peer-reviewed paper, replicated on the same US period), CONTESTED out of sample** (no US data after 2018 tested, fails in China, long dry spells inside the sample).

State variables named in the literature:
- **share turnover level** (high: momentum; low: reversal) — the defining variable;
- **size, liquidity, analyst coverage** (stronger in the largest) — abstract;
- **nearness to the 52-week high** (winners near highs carry it) — Chen et al.;
- **systematic versus residual part of the move** (systematic continues, residual reverses) — Baldi-Lanfranchi et al. 2026 (11-29 note);
- **end-of-month days** (the last three trading days carry reversal; excluding them strengthens momentum) — 2018 draft;
- era: no momentum mid-1970s to 1980s.

## Events a rule would get in a 200-stock universe (my arithmetic)

- It is a monthly cross-sectional rule: **12 formation dates a year**, so about **12 independent observations a year**, about 120 over 2016–2026. The names held each month are many but move together.
- Example size: top turnover fifth of 200 = 40 stocks; top fifth of those on last month's return = 8 winners a month, about 96 entries a year.
- Power: 1.37% a month at t = 4.74 over 666 months implies a monthly long-short volatility of about 7.5% (1.37 / 4.74 × √666). Over 120 months the full effect would give t ≈ 2.0; half the effect (the long leg if symmetric, or post-publication decay) t ≈ 1.0. **A ten-year test cannot reach t = 3 even if the effect is fully intact.** (My arithmetic; long-leg volatility relative to a coin-flip twin would be lower, so this is a rough bound.)
- Cost: one round trip a month at 2 bp is small against 0.5–1.4% a month.

## What the lab can and cannot measure

- **Cannot directly:** turnover, which needs shares outstanding (not in the lab's data). Free source: SEC EDGAR XBRL company facts (shares outstanding from 10-Q/10-K cover pages); a new source needs the owner's yes (11-29 note).
- **Can:** last month's return from daily bars; the version that skips the last three trading days; distance to the 52-week high; dollar volume and volume relative to the stock's own history (a different variable from the turnover level the paper sorts on); market/sector-adjusted (systematic versus residual) split of the move.
- Within the lab's universe, all 200 names are high-turnover by market standards, so the paper's high-versus-low sort inside a 200-name pool is narrower than its full-market sort (my inference).

## Leads not followed

Full text of the RFS paper (large-cap table, long-leg returns, cost model); the Alpha Architect summary (403); Medhat's personal-site PDF (404); the dmurav.com replication report; Google Scholar "cited by" (not reachable).
