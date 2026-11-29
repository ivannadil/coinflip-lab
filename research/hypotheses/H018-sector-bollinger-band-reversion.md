---
id: H018
title: Own each sector fund from a close below its own lower Bollinger band until a close back at its middle line
family: liquidity_provision
status: CARD
novelty: transplant
strategy: sector_band_reversion
params:
  sectors:
  - XLB
  - XLE
  - XLF
  - XLI
  - XLK
  - XLP
  - XLU
  - XLV
  - XLY
  length: 20
  k: 2.0
  timing: close
  max_slots: 3
'null': custom
t_hurdle: 3.0
registered: '2026-11-28'
neighbors:
- label: enter and exit at the next open (strict)
  params:
    timing: open
- label: lower band at 1.5 standard deviations
  params:
    k: 1.5
- label: fixed one-ninth slot per sector
  params:
    max_slots: 9
benchmarks:
- SPY
post_publication_from: '2007-01-01'
sources:
- Lento, Gradojevic & Wright (2007), Applied Financial Economics Letters 3(4)
- Nagel (2012), RFS 25(7)
- Moskowitz & Grinblatt (1999), JF 54(4)
- Grobys & Kolari (2020), Journal of Financial Research 43(1)
- Da, Liu & Schaumburg (2014), Management Science 60(3)
- Du (2009), International Research Journal of Finance and Economics 33
- Liu & Fu (2011), Journal of Economics and Management 7(1)
- Hameed & Mian (2015), JFQA 50(1-2)
---

## Why this card exists
The owner's band idea (H017), applied to many funds at once so there are many more trades. Each of the nine
original Select Sector SPDR funds is watched on its own price, with the same band rule as H017's baseline.

## Originality
Transplant: the contrarian band rule moved from index prices to sector funds. The notes found no
peer-reviewed test of daily or weekly reversal across the nine sector SPDRs. The only direct item is a
paywalled practitioner backtest (Concretum, 2026), which was not read and is not counted as evidence.

## Mechanism
The same as H017: a fund that falls far below its own recent range has, on this story, been pushed there by
sellers in a hurry, and the buyer is paid by a discount that fades (Nagel 2012; Nagel also reports that even
industry-level reversal pays when VIX is high, per the 2026-11-21 note, entry 5). A sector can be hit by
selling that has nothing to do with its own news: a fund leaving energy stocks, a hedge on banks, a large
redemption from one sector fund.

The literature mostly points the other way, and that has to be said plainly:
- Across industries at one month, returns continue rather than reverse (Moskowitz and Grinblatt 1999, whose
  specific one-month claim is UNVERIFIED on the full text; Grobys and Kolari 2020).
- Da, Liu and Schaumburg (2014) find that the across-industry part of the classic stock reversal is in fact
  momentum. Reversal lives within industries (Hameed and Mian 2015), at the single-stock level, which this
  lab cannot test yet.
- At one week the evidence is split: US weekly industry portfolios continue (Du 2009, a low-tier journal);
  Taiwanese weekly industry data reverse (Liu and Fu 2011).
- Industry-wide moves tend to carry common news, and news moves continue.

So the literature predicts that a sector which broke its own band does no better, and possibly worse, than
another sector held on the same days. This card tests the owner's claim against that prediction.

## Prediction
When a sector fund closes below its own lower band (20 sessions, 2 standard deviations), that fund, held from
that close until its first close at or above its own middle line, earns more after costs than another sector
fund held over exactly the same segments with the same weight. The whole sleeve also earns a positive
regression alpha against holding SPY.

## Rules
Parameters of `sector_band_reversion`:
- `sectors`: the funds watched, each on its own price (the nine listed above).
- `length` and `k`: the band window and width, exactly as in H017 (20 sessions, 2.0).
- `timing`: `close` (near-close, baseline) or `open` (strict), exactly as in H017.
- `max_slots`: the cap on one sector's weight is 1 / `max_slots` (3, so one third of capital).

Each sector runs its own copy of the H017 state machine on its own adjusted closes: the band M[t], S[t], L[t]
from its last 20 closes (population standard deviation); the state turns on at a close below L[t] and off at
the first later close at or above M[t]; a repeat close below the band while on changes nothing; no stop and no
time limit. The states of different sectors never interact, except through the weights below.

Weights. After the close of session t, let n be the number of sectors whose state is on. Each sector that is
on gets weight 1 / max(max_slots, n), which equals min(1/3, 1/n) at the baseline. Sectors that are off get
zero. So one, two or three sectors on means one third each (one third, two thirds or all of capital invested);
four or more on means equal weights summing to 100%. The rest of capital is cash.

When n changes, every held sector is resized at the same auction (for example, a fourth sector turning on cuts
the three already held from 1/3 to 1/4). Those resizing trades pay the normal 1.5 basis points a side on the
change in weight. If floating-point rounding makes the weights sum to slightly more than 1, the programmer
scales them down so the sum is at most 1.

Segments earned. With timing `close` (baseline): the weight of night[s] and day[s] for each sector both equal
that sector's weight computed after the close of s-1. With timing `open` (strict neighbour): the weight of
day[s] equals the weight computed after the close of s-1, and night[s] carries the weight computed after the
close of s-2. All orders, entries, exits and resizes are auction orders.

Start of the data. All nine funds start on 1998-12-22, and SPY (the benchmark) earlier, so the test starts on
1998-12-22. A sector has no state until it has 20 adjusted closes; before that it is off.

Missing values. If a sector's current close or any close in its window is missing, that sector's state is
carried unchanged and it is counted in n with its carried state. No new entry or exit is made for that sector
on that session. Validated data should not contain such gaps; the backtester logs any it meets.

End of the test. Positions open on 2021-12-31 pay no exit cost.

Near-close declaration (timing `close`). The class sets `near_close_proxy = True`. The live order uses each
sector's price a few minutes before the close as the stand-in for its close. Only closes are read.

## When each input is known
The same as H017, for each of the nine funds: earlier closes are known; the current close is a near-close
stand-in at baseline, or the official close used at the next open in the strict neighbour. The count n is
known as soon as the nine states are.

## Baseline parameters and why
- `length` 20 and `k` 2.0: the same standard band settings as H017 (UNVERIFIED in the notes), so the two cards
  test one idea on one fund and on nine.
- `timing` close: as H017.
- `max_slots` 3 (cap of one third): no single sector may carry the sleeve. A sector can fall a long way on its
  own news (banks in 2008, energy in 2020), and with no stop the cap is the only limit on one bad trade. One
  third also means the sleeve is fully invested only when three or more sectors break together, which in
  practice is a broad sell-off, where the liquidity story is strongest.
- The nine original sector funds: the only sector funds with history from 1998. The two later ones (real
  estate and communication services) start too late.

## Coin-flip twin
Custom: relabel the sectors. For each twin, draw one uniformly random permutation p of the nine sector labels
(every ordering equally likely). The twin's weight for sector p(i) on every segment equals the strategy's
weight for sector i on that segment. The timing, the number of sectors held, the total exposure and the total
cost are therefore identical; only which sector is held changes. 500 twins, the runner's standard number for
custom twins.

This asks one question: does the sector that broke its own band do better than another sector held on the same
days? It does not ask whether the timing beats SPY; gate G8 (alpha against SPY) covers that. The runner also
reports the generic time-shift twins.

Because breaks cluster in market-wide sell-offs, many twins will hold sectors that were also falling on the
same days. That makes the test hard to pass, which is the intention: it isolates the claim that is specific to
"this fund left its own range".

## Neighbours (declared before any run)
- Strict timing (enter and exit at the next open), as in H017.
- Lower band at 1.5 standard deviations, as in H017.
- A fixed one-ninth slot per sector (`max_slots` 9): each sector, when on, holds 1/9 of capital whatever the
  others do. This removes the resizing trades and the heavy weights when few sectors are on, and tests whether
  the result depends on the capital rule.

## Expected trades, costs and feasibility
Not counted. A fair guess is about one and a half times SPY's entry rate per sector: SPY has about 4.4 entries
a year, so perhaps six or seven a year per sector, or somewhere near 50 to 60 a year across the nine, and on the
order of a thousand trades over the 23 years before the lockbox. This is an estimate, not a count; the backtester
reports the true number. Resizing trades add cost beyond the entries and exits. Costs per entry are the same 3
basis points a round trip as H017, on a weight of at most one third.

Many trades is not the same as many independent bets. Sector breaks happen together, so a sell-off can open
five or six "trades" on one day that win or lose together. The t-statistic is computed on daily sleeve returns
with Newey-West errors, which counts that correctly; the trade count does not.

Capacity: the sector funds' auctions are far thinner than SPY's but still large next to a $10,000 account.
Whole-share rounding matters more: at one ninth of $10,000 a single share of some sector funds is a large
part of the slot. The rounding gap must be reported.

## Why it may fail
- The literature predicts the opposite sign for the twin test (see Mechanism). Industries continue at one
  month; weekly evidence is split; no peer-reviewed test of sector-ETF reversal exists in the notes.
- Crowding: the band rule is a staple of trading videos (MASTER-PROMPT section 5), so it is assumed competed
  away until our data says otherwise.
- The graveyard. H008 (dip-buying SPY) was REJECTED on G2, G8 and G9. H009 (choosing sectors by past strength)
  was REJECTED on G2, G5, G7, G8 and G9: sector selection on nine funds has already failed once in this lab.
  This card is not a rescue of either; it is the owner's band rule on its own.
- Long-only sector holdings are mostly market exposure. In a broad sell-off the sleeve holds most of the
  market; G8 may find no alpha against SPY once that is accounted for.
- No stop: a sector can keep falling for months (for example banks in 2008), and the falling middle line can
  keep the trade open through a large loss.
- The nine funds changed composition when real estate (2016) and communication services (2018) were split out
  into new funds; XLF, XLK and XLY are not the same baskets across the whole test.
- Nine assets is a tiny cross-section for a relative test; the papers used 48 or more industries.
- The near-close stand-in has to be right for nine funds, not one.

## t hurdle
3.0. No published, peer-reviewed effect is being replicated; the relevant literature points the other way.

## Tombstone
Kill rules from the bootstrap. A written review after any single sector trade losing more than 15% of that
sector's position, or after twelve months running below the relabelled twins (control bots). Retire if the
sector fund lineup or the index methodology behind it is reorganised again in a way that moves a large share
of one fund's holdings.

## Sources note
The industry and weekly sources are in `research/papers/2026-11-28-conditional-and-relative-value-reversal.md`
(topic 2), read as abstracts only. Lento et al. is in the 2026-11-28 band note (topic 2) and Nagel in the
2026-11-21 note (entry 5). The Moskowitz-Grinblatt one-month result is UNVERIFIED on the full text. The band
settings are UNVERIFIED in the notes (see H017). `post_publication_from` follows H017: the publication year of
Lento et al., whose sample end is unknown.
