---
id: H033
title: Own SPY from the opening auction to the close on VIX settlement Wednesdays
family: options_hedging
status: CARD
novelty: transplant
engine: daily
strategy: vix_settlement_day
params:
  symbol: SPY
  first_year: 2007
  hold_sessions: 1
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2018-01-01'
neighbors:
- label: hold through the close of the next session
  params:
    hold_sessions: 2
sources:
- Griffin & Shams (2018), RFS 31(4) (abstract; ScienceDaily and Bloomberg-column excerpts)
- Saha, Malkiel & Rinaudo (2019), Journal of Asset Management 20(1) (abstract; evidence against)
- Cboe VIX fact sheet, circular RG18-015, CFTC filing (excerpts; settlement rule)
- Baltussen, Terstegge & Whelan (2024), working paper (excerpts; the third-Friday analogue)
drafted_as: T05
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T05-vix-settlement-wednesday.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief lists VIX settlement mornings. Once a month, VIX futures and options settle on a special opening quotation
of the VIX, computed from the opening prices of the out-of-the-money S&P 500 options that expire 30 days later. A
peer-reviewed paper finds volume spikes in exactly those options at the settlement and large, temporary price
deviations. The index itself has never been studied on those mornings. This draft holds SPY after the settlement print.

## Originality
Transplant. Griffin and Shams measure option prices and the VIX settlement value; this draft moves the claim to SPY's
day session on the same Wednesday. It is not H021 (the night into monthly option expiration, REJECTED) or H010
(expiration week, REJECTED): the date is the Wednesday about thirty days before the next month's expiration, a
different settlement, and the held segment is the day after the print, not the night into it.

## Mechanism
- **Who trades predictably:** holders of expiring VIX futures and options, and traders who replicate or roll that
  exposure by trading the out-of-the-money S&P 500 options that enter the settlement (Cboe's own explanation of the
  volume; Griffin and Shams read it as manipulation of the print).
- **The channel to the index (the author's inference, T0):** most of the settlement's weight sits in out-of-the-money
  puts. Dealers who sell those puts at the open become long delta and sell index futures to hedge; when the
  settlement-driven option prices fall back after the print, the hedges come off and the dealers buy back. That predicts
  a depressed opening print and a recovery during the session. No source measures it.
- **Who is on the other side:** the sellers in the opening auction pushed by hedging, and liquidity providers.
- **Why it would persist:** the settlement procedure is written into the contracts; Griffin reports that deviations at
  the settlement grew after the paper was public.

## Prediction
SPY's open-to-close return on VIX settlement days exceeds its open-to-close return on other sessions of the same weekday
and year, enough for a positive excess return after costs on twelve trades a year.

## Rules
Settlement dates W, computed by the lab (Cboe Futures Exchange Rule 1202 and the VIX options terms as the author
recalls them; the notes' excerpt is cut off, so this is UNVERIFIED and must be checked against Cboe's published
expiration list before registration, as the lead checked S01's QQQ neighbour):
1. For each month M, let F = the third Friday of month M+1 (`qlab.cal.opex_days` logic, before any holiday move).
2. If F is not an NYSE session, replace F by the NYSE session before it.
3. W = the date 30 calendar days before F (a Wednesday, or a Tuesday after step 2).
4. If W is not an NYSE session, W = the NYSE session before it.
Cboe holidays are taken to be the NYSE's.

Position: for each W from January 2007 (`first_year`), weight 1 on day[W] (bought in the opening auction, sold in the
closing auction), and with `hold_sessions` 2 also night and day of the next session. Before 2007: cash. Calendar only:
strict.

Why 2007: VIX futures started in 2004 and VIX options in 2006 (author's knowledge; the notes give no start year), so by
January 2007 a monthly settlement surely existed.

Position size: 100% on held segments.

## When each input is known
Only the calendar, fixed by contract rules years ahead.

## Coin-flip twin
Custom: same weekday, same year. For each trade on W (year y), a twin holds the same segments on a session drawn without
replacement from year y's sessions with W's weekday that are not settlement days, monthly option-expiration days, or
scheduled FOMC, CPI or Employment Situation sessions. 500 twins. What it randomises: which Wednesday is held.

## Baseline parameters and why
- The day segment: under the channel above the print is depressed and the recovery comes after it. The night into the
  print (H021's design for the third-Friday settlement) would hold the depressed print, so it is not a neighbour.
- One session; the neighbour holds two, in case dealer unwinding lasts into Thursday.

## Expected trades, costs and feasibility
12 a year, 180 from 2007 to 2021 (calendar count). Cost 3 bp a round trip, 0.36% of capital a year. Feasibility: the only
size in the notes is about 31 bp of the VIX settlement value itself (ScienceDaily excerpt), a volatility number, not an
index move. No index-level size exists; the bar is 9 bp a trade.

## Why it may fail
- Notes' verdict: the distortion of the settlement print is CONTESTED (one peer-reviewed paper for, one against, the
  exchange disputes it); any SPY effect is CONTESTED because untested.
- The documented deviations last seconds ("the open price calculated just seconds later"); a daily segment may be far
  too coarse to see them.
- The put-heavy hedging channel is the author's reasoning, not a finding; the sign could be the other way.
- The dates rest on a recalled rule (above).
- Since 2022 every weekday is an S&P 500 option expiration; Wednesday's VIX settlement may be lost among them.

## t hurdle
3.0. No published effect on the index.

## Tombstone
Kill rules from the bootstrap. Retire if Cboe changes the VIX settlement procedure (for example to an auction or a
time-weighted average) or the settlement day.

## Sources note
Griffin-Shams, Saha-Malkiel-Rinaudo and the Cboe excerpts are in
`research/papers/2026-11-29-settlement-and-roll-calendars.md` (timing table, A1 to A5); Baltussen et al. in
`research/papers/2026-11-29-options-pinning-and-dealer-gamma.md` (topic 2). `post_publication_from` is the year Griffin
and Shams was published.
