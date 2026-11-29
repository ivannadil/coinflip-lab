---
id: H035
title: Each month, split capital between SPY and IEF by an equal-weight vote of two cross-asset signals (credit and the T-bill rate)
family: forecast_combination
status: CARD
novelty: intersection
engine: daily
strategy: cross_asset_vote
params:
  stock: SPY
  bond: IEF
  credit: LQD
  bill_months: 12
  alternative: bond
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2018-04-01'
benchmarks:
- SPY
- IEF
neighbors:
- label: cash instead of IEF for the unfavourable share
  params:
    alternative: cash
sources:
- CXO Advisory (LeCompte, Apr 2018), "Bond and Stock ETFs Lead-lag", PRACTITIONER (full page)
- Goyal, Welch & Zafirov (2024), RFS 37(11) (results table on the author's page; T-bill row after Campbell 1987)
- Campbell & Thompson (2008), RFS 21(4) (abstract; sign restrictions)
- Rapach, Strauss & Zhou (2010), RFS 23(2) (abstract; why equal weights)
- Smith & Wallis (2009); Timmermann (2006) (abstracts; the combination puzzle)
drafted_as: T07
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-3/T07-two-signal-vote-spy-ief.md` under the owner's instruction (`research/drafts/slate-3/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-3/RECONCILIATION.md`.


## Why this draft exists
The brief allows at most two "model" entrants, one of them an equal-weight vote of pre-specified simple signals. This
is that entrant. Each member is a lead from the lab's notes, computable from the lab's own data, and not a rule the lab
has already run. No weight is fitted: the vote is the mean of the members.

## Originality
Intersection of two documented predictors of the stock market, combined with equal weights because estimated weights
are noisy (the forecast-combination literature). The credit member is a practitioner finding (LQD's past month leads
SPY's next month). The T-bill member is one of the few predictors with a positive out-of-sample R-squared in the newest
comprehensive re-test (Goyal, Welch and Zafirov: 0.14%). Neither is in the registry; H022 (REJECTED) timed funds by their
own ten-month trend, which this rule does not use.

## Mechanism
- **Credit first:** bond investors and dealers may act on bad news about firms' cash flows before equity investors do; a
  falling credit fund is an early warning. CXO's test found the gain mostly in the 2008 to 2009 left tail. At the bond
  level the evidence runs both ways (lead-lag note, topic 4).
- **The T-bill rate:** a short rate rising above its recent level tightens financing for leveraged investors and raises
  discount rates. The sign used here (a higher rate predicts lower stock returns) is the author's knowledge of Campbell
  (1987); the notes give the row's out-of-sample R-squared but not its sign (UNVERIFIED).
- **Why a vote:** each signal is weak and unstable; an average is less sensitive to which one happens to work (Stock and
  Watson; Smith and Wallis). Equal weights are pre-specified, so no result can choose them.
- **Who is on the other side:** investors who react late to credit and funding conditions. This is a slow-information
  story, not a forced flow, the weakest mechanism type in the lab's list.

## Prediction
The vote-weighted mix of SPY and IEF earns more, after costs, than the same weights dealt to other months of the same
year, and a positive alpha against holding SPY and IEF.

## Rules
At the close of the last session of each month M:
- s1 = 1 if LQD's total return over month M (adjusted close at M's last session / adjusted close at the last session of
  M-1, minus 1) is above 0; else 0.
- s2 = 1 if the T-bill rate at M's last session is at or below the average of its values at the last sessions of the 12
  months before M; else 0. The rate is the lab's RF series (`^IRX` / 100, forward-filled, floored at zero;
  `research/CONVENTIONS.md`). Detrending against the 12-month average is the author's choice: the level moved from about
  5% to 0% over the test, so a fixed threshold would mean nothing.
- Stock weight w = (s1 + s2) / 2, so 0, 0.5 or 1. Bond weight 1 - w (`alternative: bond`), or cash (`alternative: cash`).
- Holding: from the opening auction of the first session of M+1 to the opening auction of the first session of M+2, as
  H022: day[first session of M+1], then every night and day segment up to and including night[first session of M+2].
  A weight that does not change from one month to the next does not trade.
- Strict: decided after the month-end close from that close and earlier data, traded at the next opening auction.
- Start: LQD's first full month is August 2002; the first holding starts in September 2002. The test starts on 2002-07-30
  (first date all three funds have data); before the first holding, cash.
- Missing values: a member that cannot be computed counts as 0 (unfavourable), so the rule leans to the bond.

## When each input is known
LQD's month return and the T-bill rate: at the month-end close. The order goes to the next opening auction.

## Coin-flip twin
Custom: within each calendar year, the monthly weight pairs (w, 1 - w) are dealt to that year's months in a random order
(one permutation per year; a partial first or last year permutes only its own months). 500 twins. What it randomises:
which months get the stock-heavy weights. It keeps how often each weight is used, the year, and roughly the turnover.
The runner also reports the generic shift twins.

## Baseline parameters and why
- Two members: the only two leads in the notes with a computable series, a monthly horizon and a sign the author can
  state. Oil, metals and industry signals were left out (signs flip, or are not on the opened pages; oil is DEAD in GWZ).
- Month-end decisions and one-month holding: the horizon of both sources.
- IEF as the alternative: the lab's intermediate Treasury fund; cash is the neighbour.

## Expected trades, costs and feasibility
Not counted. My estimate: the stock weight changes in perhaps four to six months a year; trades (runs of positive weight,
counted per fund) about 100 to 130 from 2002 to 2021, above G1's 60. A signal count is needed before registration. Cost:
at most 2 x 1.5 bp on a full switch, so under 0.2% of capital a year.

## Why it may fail
- Notes' verdicts: single predictors DEAD out of sample (Welch-Goyal; GWZ), apart from a handful including the T-bill
  rate, whose out-of-sample R-squared of 0.14% is tiny; the LQD lead is one in-sample practitioner test whose gain came
  from one crash; equal-weight votes of simple rules: no direct evidence.
- Rate cuts come in recessions, when stocks fall first (2001, 2008, 2020): the T-bill member said "favourable" then.
- Twenty years and two crashes give few independent episodes; G5 checks the year spread.

## t hurdle
3.0. A new combination.

## Tombstone
Kill rules from the bootstrap. Review if the vote trails its coin-flip twins for twelve months running.

## Sources note
CXO's LQD test is in `research/papers/2026-11-29-lead-lag-among-the-funds.md` (topic 4); Goyal-Welch-Zafirov, Campbell-
Thompson and Rapach-Strauss-Zhou in `research/papers/2026-11-29-combination-forecasts-and-votes.md` (entries 2, 3, 7); the
combination puzzle in `research/papers/2026-11-28-fair-contests-on-past-data.md` (item 13). Campbell (1987) was not
opened. `post_publication_from` is the first month after CXO's March 2018 sample end.
