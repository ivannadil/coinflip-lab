---
id: H021
title: Own SPY from the close before monthly option expiration to the opening auction of expiration day
family: options_hedging
status: CARD
novelty: transplant
engine: daily
strategy: expiration_morning_drift
params:
  symbol: SPY
  months: all
'null': custom
t_hurdle: 3.0
drafted: '2026-11-29'
post_publication_from: '2022-01-01'
neighbors:
- label: non-quarterly months only (no SPY ex-dividend night, no triple-witching day)
  params:
    months: non_quarterly
- label: QQQ
  params:
    symbol: QQQ
sources:
- Baltussen, Terstegge & Whelan (2024), "The Derivative Payoff Bias", working paper, AEA 2025 (search excerpts only, every number UNVERIFIED)
- Golez & Jackwerth (2012), JFE 106(3) (abstract)
- Ni, Pearson & Poteshman (2005), JFE 78(1) (abstract)
- Ni, Pearson, Poteshman & White (2021), RFS 34(4) (abstract)
- Stivers & Sun (2013), JBF 37(11) (via the 2026-11-21 calendar note; the source of rejected H010)
- Adams, Dim, Eraker, Fontaine, Ornthanalai & Vilkov (2026), working paper
- Xu (Cboe, Sept 2023), PRACTITIONER
drafted_as: S01
registered: '2026-11-29'
---

> Registered on 2026-11-29 from `research/drafts/slate-2/S01-expiration-morning-drift.md` on the owner's yes ("Yes, run all nine"; `research/drafts/slate-2/APPROVED.md`). Only the id and status changed; the rules below are the draft's. Implementation choices: `research/drafts/slate-2/RECONCILIATION.md`.


## Why this draft exists
The owner asked for creative ideas, with someone predictable on the other side. Monthly S&P 500 index options
do not settle on a closing price. They settle on the "special opening quotation" (SOQ): a value built from each
member stock's opening price on expiration morning. A 2024 working paper reports that prices drift up from
Thursday's close into that settlement and give it back right after. SPY's opening auction is the lab's nearest
tradable print to the settlement. This draft holds SPY over exactly that one night and nothing else.

## Originality
Transplant. The paper measures the settlement value of the index options (and, it says, equity futures) against
Thursday's close, 2003 to 2021. This draft moves the claim to SPY's own opening auction, a different print, on
the lab's daily bars from 1993. It keeps only the long side: the drift up into the open. The reversal after the
settlement would need a short.

## Mechanism
- **Who trades predictably:** option market makers. In the last hours before a morning settlement, the delta of
  at-the-money options changes fast with the passage of time alone (the notes call this "charm"). Market makers
  must re-hedge even when the price does not move. The paper ties the drift to this channel (options note,
  topic 2). Pre-open trading is thin, so the hedging moves prices more easily then.
- **Who is on the other side:** holders of the expiring options, whose payoffs are fixed by the opening prints.
  Per a paper excerpt, retail investors as a group are net delta negative there and lose at least $3.8 billion a
  year. Per a press excerpt, buyers of bullish calls gain about $2.8 billion a year compared with settlement at
  Thursday's close.
- **Why it would persist:** the settlement rule is written into the contracts, and the hedging is forced by the
  clock, not by a view. The paper discusses manipulation but says it cannot be proved.
- **Related evidence:** S&P 500 futures move away from the at-the-money strike just before index options expire
  (Golez and Jackwerth 2012, sample 1992 to 2009). Hedge rebalancing by option market makers moves underlying
  prices on expiration dates (Ni, Pearson and Poteshman 2005) and beyond them (Ni et al. 2021).

## Prediction
On each monthly option-expiration session F, SPY's total-return move from the close of the session before F to
the opening auction of F (night[F]) is larger than on ordinary nights of the same weekday in the same year, by
enough to leave a positive excess return after costs on about 12 trades a year.

## Rules
Parameters of `expiration_morning_drift`:
- `symbol`: the fund held (SPY).
- `months`: `all` (every month) or `non_quarterly` (every month except March, June, September and December).

Expiration sessions. F is given by `qlab.cal.opex_days`: the third Friday of the month, or the session before
it when that Friday is a market holiday (Good Friday; from 2022 also Juneteenth). That is the morning on which
the monthly S&P 500 index options settle.

Position. For each F in the chosen months: buy the fund in the closing auction of the session before F, and sell
it in the opening auction of F. Return earned: night[F] only. In engine terms, the weight of night[F] is 1, and
every other night and every day segment is 0. Two expirations are never on consecutive sessions, so trades never
touch.

Calendar only. The orders depend on no price, so the rule is strict (no near-close stand-in).

Start and end. SPY's test starts on 1993-01-29; the first trade is the night into 1993-02-19. For QQQ the test
starts on 1999-03-10. No trade is open at the end of the pre-lockbox test (the December expiration is always
before 22 December).

Dividends. In March, June, September and December SPY usually goes ex-dividend on the expiration Friday itself
(the scheduled-flows note, timing table, PRACTITIONER sources), so night[F] is then the ex-dividend night. Under
`research/CONVENTIONS.md` the night return is measured on total-return prices (adjusted open = open x adj_close /
close), so the dividend is credited in night[F] and offsets the drop in the raw opening price. Nothing special
is done. Two consequences: those trades rest on Yahoo's dividend adjustment being right on those dates (the lab
has no second source for it), and the report must show quarterly and other months separately (a descriptive
split, not a trial). QQQ's ex-dates are wherever its daily file puts them; the same total-return rule applies.

Missing values. If the open of F or the close before it is missing, there is no trade for that F. Validated data
should have no such gap; the backtester logs any it meets.

Position size: 100% of the bot's capital in the fund on the held nights; cash otherwise.

## When each input is known
Only the calendar. Option-expiration days follow a fixed rule and are known years ahead. The closing-auction
order before F and the opening-auction sale on F are both fixed in advance.

## Baseline parameters and why
- The window, from the close before F to the open of F: the paper's window is Thursday's close to the Friday
  settlement value, and SPY's opening auction is the closest print the lab can trade. Holding past the open would
  hold the reversal the paper reports "immediately after" settlement, so the day segment is left out.
- Every month: the paper's effect is for monthly expirations.
- SPY: the lab's S&P 500 fund, with the longest history.
- Neighbours: non-quarterly months, which removes the three things that coincide with quarterly expirations
  (SPY's ex-dividend night, the quarterly index rebalance, and "triple witching", when index futures expire too;
  scheduled-flows note, timing table); and QQQ, a second index fund with large monthly index options.

## Coin-flip twin
Custom: keep the night, move the date. For each strategy trade on F (calendar year y), a twin holds night[s] for
a session s drawn uniformly without replacement from the pool of year y. The pool is every session of year y
that has the same weekday as F, whose previous session is the previous calendar day (an ordinary one-night gap),
and that is not an option-expiration session, not a scheduled CPI or Employment Situation release session (rows of
`data/reference/macro_release_dates.csv` with `scheduled` not 0), and not a scheduled FOMC announcement session.
500 twins.

What it randomises: which night of that weekday is held. It asks whether the night into expiration beats ordinary
Thursday-to-Friday nights of the same year. Release and FOMC sessions are kept out of the pool so that twins do not
pick up those nights' own premia or noise. The runner also reports the generic shift twins.

## Neighbours (declared before any run)
- Non-quarterly months only (about 8 trades a year): the effect without SPY's ex-dividend night, the quarterly
  index rebalance and triple witching.
- QQQ: the same night in the Nasdaq-100 fund.

## Expected trades, costs and feasibility
12 trades a year: 347 nights from February 1993 to December 2021 (a calendar count, my arithmetic; no price was
read). The non-quarterly neighbour has 231, QQQ 274. Cost: 1.5 basis points a side, 3 bp a round trip, so 36 bp of
capital a year. In the market one night a month.

Feasibility. The paper's average is 18.5 bp per expiration (excerpt, UNVERIFIED), above the lab's bar of 9 bp a
trade (three round trips). Power, my arithmetic with an assumed night standard deviation for SPY of 0.6 to 0.7%:
at 18.5 bp the expected t-statistic over 1993 to 2021 is about 5; at half that size about 2.6, below the hurdle.

Capacity: SPY's opening auction is very deep.

## Why it may fail
- Everything about the effect is UNVERIFIED. The size, the 2003 to 2021 sample and the reversal window come from
  search excerpts; the PDFs did not render. Notes' verdict: ALIVE per the authors' own sample, with no
  independent test.
- SPY's open is not the settlement value. The SOQ is built from each stock's own opening trade, many after 09:30.
  SPY's opening auction prices the basket at 09:30 from futures and early prints. Part of the drift may come after
  SPY's open, and the reversal may start before the SOQ is complete.
- No out-of-sample years before the lockbox: 1993 to 2002 are before the paper's sample and 2003 to 2021 inside it.
  Gate G6 can only be judged in the lockbox.
- Daily expiries since 2022 changed dealer positioning. Expiring same-day options damp intraday volatility (Adams
  et al. 2026), and market makers' net same-day gamma is small next to futures volume (Cboe, PRACTITIONER). The
  monthly morning settlement is still distinct, but the hedges around it may now be small next to everyday flow.
- Publication: the paper was presented in 2025. A widely reported drift into a fixed print is easy to
  pre-position against.
- The graveyard. H010 (own SPY in option-expiration week, Monday to Friday) was REJECTED, and night[F] is one of
  the segments it held. This draft is not H010 with a filter. It rests on a different paper and a different
  mechanism (the morning settlement, not dealers unwinding hedges over the week), it holds only the night that
  mechanism names, and it was written without any segment-level result of H010 (none was seen). But
  expiration-week SPY has already failed once in this lab.
- Price data. Yahoo's SPY opens differ from nasdaq.com's on 0.6% of days (`PROJECT_STATUS.md`, known
  limitations). This rule exits at the open, so a wrong open moves its result directly.
- The QQQ neighbour assumes that monthly Nasdaq-100 index options also settle on a morning quotation. That is the
  author's understanding, not something in the lab's notes (UNVERIFIED). Check it on the exchange's product page
  before registration; if it is false, replace the neighbour before any run.
- Crowding: "OPEX" effects are a staple of trading commentary.

## t hurdle
3.0. The source is an unrefereed working paper read only through excerpts, and the trade uses a different print
(SPY's opening auction) from the one the paper studies.

## Tombstone
Kill rules from the bootstrap. Retire if monthly S&P 500 index options stop settling on a morning special opening
quotation, or if the monthly expiration day moves. Review if, over any year of live trades, the open price the bot
is booked at differs from the exchange's official open on more than one trade.

## Sources note
Baltussen-Terstegge-Whelan, Golez-Jackwerth, Ni et al. (2005 and 2021) and the Cboe note are in
`research/papers/2026-11-29-options-pinning-and-dealer-gamma.md` (topics 1 to 4). Adams et al. is in
`research/papers/2026-11-21-intraday-liquidity-trend-and-niches.md` (entries 1 and 2). Stivers and Sun is in
`research/papers/2026-11-21-calendar-overnight-and-flow-effects.md` (entry 6). SPY's ex-dividend timing is in
`research/papers/2026-11-29-scheduled-flows.md` (timing table). `post_publication_from` is the first date after the
paper's 2003 to 2021 sample.
