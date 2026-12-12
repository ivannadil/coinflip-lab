# A stacking claim, checked on the lab's data (2026-12-12)

A method check, not a hypothesis: no card, no trial, no lockbox look (like the noise tests). Pre-lockbox data only;
nothing after 2021-12-31 was read. Script `reel_recipe.py` (fixed seeds, runs in about 5 seconds), output
`results.txt`.

## Why

On 2026-12-12 the owner sent a trader's short video and asked for it to be built on, changed by what the lab has
found. Its caption claims:

- one signal on its own: Sharpe 0.64; five stacked: 1.68; ten: 2.12; all 23: 2.77, with costs, "over 3 every year
  since 2024", 50 of 59 months up;
- "None of the signals got better. They just don't move together." Average correlation 0.13;
- the recipe: 1. find signals that work a little on their own (even a Sharpe of 1 is fine); 2. make sure they don't
  move together; 3. size them and stack them.

The arithmetic is right: it is the fundamental law (the lab's note
`research/papers/2026-12-11-signal-stacking-and-realistic-sharpe.md`, which also has the realistic numbers). What the
video cannot show is how the 23 were found, and whether the years shown are years they were chosen on.

## What was checked

The recipe exactly as written, applied to signals that cannot work:

- 2,000 random on/off switches, each on one of the lab's 21 funds, long or in cash (long-only and unlevered, as the
  lab trades), 1.5 bp per switch. Average spells on and off of 5 to 60 sessions, drawn at random.
- Chosen on 2007-04-12 to 2014-06-30 ("pick years"), then followed on 2014-07-01 to 2021-12-31 ("after"), which the
  recipe never sees.
- Step 1 keeps switches with a Sharpe of at least 0.6 in the pick years. Step 2 adds them best first while their
  average correlation with those already in stays at or below 0.13 (the video's figure) and no pair is above 0.5.
  Step 3 sizes them to equal risk on the pick years.
- 20 independent runs. Alongside: 23 switches taken as they come, with steps 1 and 2 skipped (plain
  diversification), and the lab's twin test for the 23-stack (500 twins, each switch's on/off pattern shifted in time)
  in both periods, for 5 runs.

## Results (medians of 20 runs)

| Coin-flip stack, picked by the recipe | Pick years | After |
|---|---|---|
| Best single switch | Sharpe 1.36 | 0.45 |
| 5 stacked | 2.52 | 0.74 |
| 10 stacked | 2.79 | 0.87 |
| 23 stacked | 2.98 | 0.90 |
| Average correlation of the 23 | 0.08 | 0.12 |
| Months up | 79% of 87 | 64% of 90 |
| 23 switches taken as they come (no picking) | 0.73 | 0.87 |

Twin test of the 23-stack (5 runs): in the pick years it beat all 500 of its twins every time (p 0.000); after, it
did no better than its twins in any of the five (p 0.46 to 0.90).

## What it means

1. **The recipe makes the video's numbers out of coin flips.** On the years it is chosen on, a stack picked this way
   shows a Sharpe near 3 and steady months whatever its parts are. So a stack's numbers mean something only if its
   parts were fixed before the years being judged, and it beats its twins on years it never saw.
2. **Low correlation is the easy part.** Coin flips reached 0.08. The hard part is parts with real edge: a stack
   multiplies edge and cannot create it.
3. **What is left afterwards is plain diversification.** After the pick years the picked stack earned 0.90 and
   unpicked coin flips 0.87: what owning stocks, bonds, gold and credit together earned in 2014-2021, a kind stretch
   for both stocks and bonds. It is real, but it is not edge, and the twins match it. H041 found the same (Sharpe 0.91,
   twins p 0.71).

## Why no stack card was written

- **Funds.** Most published fund signals are already tested here and rejected: trend (H022, H026), turn of the month
  (H003), combinations (H035, H036, H041), carry (H039), exits (H038). The untested ones with published support are
  few: return seasonality (Keloharju, Linnainmaa and Nyberg 2016), long-term reversal as a value proxy (Asness,
  Moskowitz and Pedersen 2013) and volatility-managed exposure (Moreira and Muir 2017, contested). Three parts is
  H041's situation again, not breadth.
- **Stocks.** The stock gates judge 2016-04 to 2021-12 before the lockbox. Over those 5.75 years SPY itself earned
  17.1% a year over cash at a Sharpe of 0.95, a t of about 2.27, below G2's 3.0. A long-only stock stack would have to
  beat the market by a wide margin just to be testable.
- So a card now would be a predictable rejection, or would have to reuse rejected parts (a rescue).

## What would give a stack a fair chance (the owner's decisions, not urgent)

- **Long-short paper research.** Long-only throws away the "avoid" half of a stock signal. The fundamental law's
  transfer coefficient is about 0.3 for a constrained long-only book against 0.7 to 0.8 for long-short (Clarke, de
  Silva and Thorley 2002, in the stacking note). Today the lab is long-only everywhere (`CONVENTIONS-STOCKS.md`).
- **More years of stock history** before 2016 (PROJECT_STATUS Needs you 00d): breadth and years together are what a
  stack of weak signals needs.

Until then, any stack card must fix its parts and weights before any of their results, and is judged against its
twins on years it never saw (lesson recorded on H041 in `research/memory/lessons.yaml`).
