---
id: H039
title: Hold 7-10 year Treasuries (IEF) while the 10-year minus 3-month yield spread is positive, T-bills otherwise
family: carry
status: CARD
novelty: replication
engine: daily
strategy: treasury_carry_slope
params:
  fund: IEF
  spread: T10Y3M
  threshold: 0.0
'null': shift
t_hurdle: 2.0
benchmarks:
- IEF
post_publication_from: '2013-01-01'
neighbors:
- label: long Treasuries (TLT) instead of IEF
  params:
    fund: TLT
- label: hold only while the spread is above 0.5 points
  params:
    threshold: 0.5
- label: hold only while the spread is above 1.0 point
  params:
    threshold: 1.0
sources:
- Koijen, Moskowitz, Pedersen & Vrugt (2018), "Carry", Journal of Financial Economics (accepted manuscript read; research/papers/2026-12-11-carry-across-assets-and-bond-term-premium.md, entry 1)
- Ilmanen, Israel, Lee, Moskowitz & Thapar (2021), "How do factor premia vary over time? A century of evidence" (same note, entry 3)
- Thornton & Valente (2012); Andreasen, Engsted, Moller & Sander (2021); Bauer & Hamilton (2018) (same note, entries 10, 15, 12)
- FRED series T10Y3M, 10-year minus 3-month constant-maturity Treasury spread, daily from 1982-01-04 (downloaded 2026-12-11 on the owner's yes; research/drafts/slate-4/APPROVED.md)
memory_checked: [H022, H035, H007, H024, H027]
registered: '2026-12-11'
---

## Why this card exists

The owner asked for carry: "you're exposed to beta and you get compensated for it" (2026-12-11). The lab has never
tested carry. The scout's note (2026-12-11) found that published carry is a long-short futures strategy the lab cannot
trade, and that the one piece that maps onto a long-only fund is bond carry in one country through time, which is
almost exactly the term spread (KMPV: bond carry 94% correlated with a plain yield-spread strategy). This card is that
piece, in the form KMPV call time-series carry: long when carry is positive, out otherwise.

## Honest prior

- **The evidence is WEAKENED out of sample** for long-only slope timing: Thornton and Valente found no economic value
  over 1970-2010; the nearest long-only test (Andreasen et al., no shorting) gained 0.3% to 1.3% a year, not
  significant; bond carry's Sharpe fell from about 1 before 1984 to 0.37 after (Ilmanen et al.).
- **G1 will very likely fail.** Carry changes slowly. The spread's sign flipped about four times from 2002 to 2021
  (a count on the lab's in-house proxy, positions only), so the rule makes only a handful of trades, far under G1's 60.
  A rule that fails only G1 is INSUFFICIENT_DATA, not REJECTED. That outcome is itself the honest answer: a slow
  premium cannot be told from luck in twenty years of one market.
- It runs anyway because the owner asked for carry, because it is the only form the literature supports for a
  long-only trader, and because it is a declared component of this week's stack (H042), whose weights were fixed
  before any component's result.

## Mechanism

Holders of longer Treasuries are paid a term premium for bearing duration risk. When the curve slopes up, a holder
earns more than the bill rate if yields do not rise (carry); when it inverts, holding duration pays less than bills
unless yields fall. Who is on the other side: investors who want short-dated safety (money funds, banks' liquidity
books) and accept a lower yield for it.

## Prediction

Holding IEF only in months that begin with a positive 10-year minus 3-month spread earns more, after costs and over
T-bills, than holding it for the same number of months at random times (G3), and more than its stake in IEF explains
(G8).

## Rules

- **The spread** is FRED's T10Y3M (percentage points), stored in the lab's cache as a data-only series named T10Y3M
  (its value as open, high, low and close; never traded). FRED publishes a day's value after that day, so the rule
  reads the value of the session **before** the decision session (a one-session publication lag). Missing values
  are filled forward from the last published value.
- **Decision:** after the close of the last session of each month (the decision session), if the spread read as
  above is above `threshold` (0 for the baseline), the fund's slot is on for the coming month, otherwise off.
- **Holding:** strict timing, as H022. A slot that is on holds the fund (100% of capital) from the opening auction
  of the first session of the coming month to the opening auction of the first session of the month after. Stated
  as segments: day[first session of M], every night and day segment after it, through night[first session of M+1].
  A slot that stays on does not trade. Off: T-bills (cash) for the same stretch.
- The test starts at the fund's first session with a spread value (IEF: 2002-07-30); the first decision is at the
  first month-end after that.

## Coin-flip twin

The generic one: the same on-and-off pattern shifted in time (2,000 twins). It asks whether the months after a
positive spread pay more in IEF than other months.

## Neighbours (three, declared now)

1. TLT (20+ year Treasuries) instead of IEF: more duration, the same signal.
2. Threshold 0.5 points: hold only while the spread is comfortably positive.
3. Threshold 1.0 point.

## Costs, capacity, data

- The lab's 1.5 bp a side; a handful of trades in twenty years.
- Capacity: none binding.
- Data: FRED T10Y3M, 11,725 rows 1982-01-04 to 2026-12-11, 186,905 bytes as served (downloaded 2026-12-11 by the
  sprint on the owner's yes). Its checksum is in the manifest of the lab's cache and in research/drafts/slate-4/DATA.md.

## Competing explanations

- **Falling rates:** 2002-2021 was mostly a bond bull market, so holding IEF almost always (as this rule does) earns
  the bull market, not carry skill. G8 (alpha against IEF) and the twins ask for more than that.
- **Inversions predict recessions, and recessions bring falling yields** (good for IEF): the rule steps out exactly
  when holding duration may pay most. Andreasen et al. find the slope's sign flips in recessions.

## Why it may fail

Everything in "Honest prior". In particular G1.

## Tombstone

Not promoted unless G1 can be met, which it cannot on this data. If it ever ran live: review after twelve months
below its twins.
