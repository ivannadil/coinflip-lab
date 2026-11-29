---
id: S11
title: Own TLT in the session before each quarterly Treasury refunding announcement, out at that session's close
family: event_risk_premium
status: AWAITING_DATA
novelty: replication
engine: daily
strategy: pre_refunding_bond
params:
  symbol: TLT
  exit: close
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2024-01-01'
neighbors:
- label: IEF
  params:
    symbol: IEF
- label: hold through the announcement, out at the next opening auction
  params:
    exit: open
sources:
- Wang & Zhao (2024), "Pre-Refunding Announcement Gains in U.S. Treasurys", SocArXiv xucf8, working paper (abstract)
- Pan & Peng (2025/26), SAIF working paper (excerpts; related pre-FOMC Treasury drift)
- Hu, Pan, Wang & Zhu (2022), JFE 145(3) (the pre-announcement premium in stocks)
---

## Status: AWAITING_DATA, and what is missing
The dates (and times) of the Treasury's quarterly refunding announcements (TRAs), from the Treasury's quarterly
refunding archive: a download the lab has not made (macro-release note, sections 2 E7 and 7). The announcement time
matters: if it is before the open, the "day before" rule below is out before the news; the notes do not give the time
(UNVERIFIED). This draft does not count toward the slate's 8 to 14.

## Why it is here
It is the owner's "buy the rumor, sell the news" for a different kind of scheduled news: how much new debt the
Treasury will sell. Wang and Zhao report that long Treasuries earn large positive returns on the day before each
quarterly refunding announcement; the pattern has held since the 1990s and grew with deficits; it is distinct from
month-end effects; a strategy trading only those four days a year has a Sharpe ratio above 4; a later version says the
gains are larger right after an FOMC meeting and near the debt ceiling, and are not explained by leakage. The notes'
verdict: ALIVE in-sample, from a single unpublished paper.

## Mechanism
The notes record no mechanism beyond those facts. The plain reading (the author's, T0): holders of duration are paid
for carrying the risk that the announcement raises planned coupon supply; some investors cut duration or hedge before
it. That is the same risk-bearing story as the pre-announcement premium in stocks (Hu et al.) and the pre-FOMC drift in
Treasuries (Pan and Peng, S06). Why it would persist: the announcement is scheduled four times a year, and supply risk
grows with deficits.

## Prediction
TLT held over the session before each refunding announcement earns more, after costs and in excess of the T-bill rate,
than TLT held over ordinary sessions of the same year with the same month-start status.

## Rules (as they would run once the dates exist)
- TRA: each quarterly refunding announcement date, from the download. P = the last session strictly before the
  announcement's time (the session before the TRA date if the announcement is before the open; the TRA session itself
  if it comes after the close).
- Exit `close` (baseline): weight 1 on night[P] and day[P]; bought in the closing auction of the session before P,
  sold in the closing auction of P.
- Exit `open` (neighbour): also the next night; sold in the next opening auction, which holds the announcement.
- Calendar only: strict. TLT from 2002-07-30.
- Dividends: TLT pays monthly; a held ex-dividend night earns the dividend through total-return prices
  (`research/CONVENTIONS.md`).
- Position size 100%.

## Coin-flip twin
Custom: for each trade, an ordinary session of the same year drawn without replacement, matched on whether it falls in
the first five sessions of its month (refunding announcements come early in February, May, August and November, near
month-start flows). Ordinary: not a refunding, FOMC, CPI or payrolls session or the session before one. 500 twins.

## Expected trades and costs
Four a year: about 78 trades in 2002 to 2021 (gate G1 needs 60). Cost: 12 bp of capital a year.

## Why it may fail
- One unpublished paper, read as an abstract; its sample runs to about 2023, so the lab's pre-lockbox years are all
  inside it.
- A Sharpe ratio above 4 from four days a year is the kind of number the lab treats as a warning, not a promise.
- Overlaps: refunding announcements often follow late-month FOMC meetings, so P can fall inside S03's post-FOMC
  windows in the same fund; S06 holds the session before FOMC.

## t hurdle
3.0. A replication of an unpublished paper with an unusually large reported Sharpe ratio.

## Tombstone
Retire if the Treasury stops announcing refunding on a fixed quarterly schedule; kill rules from the bootstrap.

## Sources note
Wang-Zhao, Pan-Peng and Hu et al. are in `research/papers/2026-11-29-macro-release-drift.md` (E7, E3, A2).
`post_publication_from` is the first date after the paper's sample, which the notes give as "the 1990s to about 2023".
