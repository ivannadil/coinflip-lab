# H043 card notes, for the lead (not part of the card)

Written 2026-12-12 with the draft of `research/hypotheses/H043-long-short-stock-stack.md`.
- Nothing was computed or run.
- No `.env` was read.
- `research/reports/` and `research/memory/regimes/` were not opened.
- Every decision in the brief, and the change criterion (f), is written into the card as given.
- This file lists where I think a decision may be wrong, and what the card still leaves open.

## A. Decisions I think may be wrong (written into the card unchanged)

### A1. The trading-cost table. This is the most important item.

**What the table is.**
- `open_auction_bps_stocks.json` is conventions 1.3's measure. It is the median of |official open - midquote in the
  first second after 09:30| for each key and year (`qlab/data/stocks.py`, `summarise_open_auction`).
- On 2026-11-29 the owner chose to replace it with "Same as the close (Recommended)". That is conventions 1.4:
  max(floor, `rest` half-spread) + 0.35 bp (`research/drafts/league-4/APPROVED.md`).
- The reason recorded then: the open was a median 9.8 bp from the midquote one second later, in both directions. The
  signed mean was -1.1 bp (standard error 0.5). So the absolute gap counts the first second's price noise as a cost,
  and an auction order crosses no quoted spread.

**Sizes.**
- The table's values run from about 1 bp (AAPL 2017: 1.31) to over 10 bp (AAL 2017: 12.39).
- Conventions 1.4 charges the top 200 about 1 to 3 bp.
- At the card's rough turnover of 10 to 16 times capital a year (ARITHMETIC, T0), trading costs come to about 0.5% to
  1.5% a year with the table, against about 0.15% to 0.4% under 1.4. G4 doubles them.
- This choice is the input most likely to decide G2 and G4.

**An inconsistency it creates.** The table sampled top-200 keys only. In the ranks 201 to 400 look, most keys would
fall back to conventions 1.4. So the replication band would be costed more cheaply than the top 200.

**Recommendation.** Decide before the commit, not after a result. Either:
- use conventions 1.4, the owner's standing choice, for every trade; or
- keep the table, and get the owner's explicit yes, because it departs from his 2026-11-29 decision.

### A2. SP15 held round the clock.

**What the catalog says.** SP15 is "long the top group, held open to close", and "the edge is in future days".

**Why holding it round the clock may matter.**
- The night half tends to reverse the day half: the night-to-day correlation is -0.26 (Glasserman).
- For the mirror signal, the catalog notes that "close-to-close, the halves cancel" (1.76 points at night against
  0.26 close-to-close, Aboody).
- So, held round the clock, SP15 may be testing a weak or null effect. The ALIVE verdict covers only the day-only
  form.

**Why day-only is not cheap.**
- It needs closing-auction trades: about 50 times capital a year for this sleeve alone. That is 0.1 of capital
  bought at every open and sold at every close.
- That costs about 1% a year at 2 bp, and about 4% at 8 bp.
- It also breaks the shadow bot's "fills at the next open".

**Options, before the commit:**
- (a) keep SP15 as written, which is what the card does;
- (b) add an inclusion criterion that a signal's published holding pattern must fit trades at opening auctions only,
  which takes SP15 out;
- (c) hold it day-only, with closing trades, which is expensive.

My lean is (a) or (b). Option (b) keeps the inclusion rule honest about what is tested.

### A3. SE04, now moot.

- SE04 already failed breadth (e) before criterion (f) existed.
- Late firms are few at any one time and absent between earnings seasons.
- The early side is visible only when the report arrives.
- By the rule, the lead's nine published signals were eight; with (f), they are seven (card, note 1 under the table).

### A4. N1 and criterion (f).

**How the card reads it.**
- No running bot reads USO or UUP today, and `qlab data refresh` fetches only the 21 funds and ^IRX (H042 build
  review, NOTE 5).
- I read (f) as passing them. They are ETFs on Alpaca's daily bars, a listed feed, so this means two more symbols,
  not a new source. That matches the lead's count of ten.
- If "already use" means per symbol, N1 fails (f) and the stack has nine sleeves at 1/9 each. Settle this now.

**A vendor switch.**
- The research run reads Yahoo's `adj_close` for USO and UUP, from the stored files.
- The shadow bot would read Alpaca's ETF bars.
- So the data change vendor between the test and live. The bot's spec should name the source, and its self-check
  should compare the two over the days they overlap.

### A5. Beta-neutral sizing and the memory rule.

**The issue.** D09's lessons (beta 1.32; most of its return was market exposure) and bank entry R003 (hedge D09's
market exposure) point the same way as the beta-neutral sizing.
- Their sources are league 4's final and D09's regime file, which cover the top 200 from 2020-01-03 to 2026-11-27.

**What the card says.** Those entries did not set the rule. It is the lead's, from the owner's words, and it has its
own published reason in the betting-against-beta construction.

**If a reviewer disagrees.** Then, under `research/memory/README.md`, those data are spent for this card, and the
planned window (to 2021-12-31) contains spent years. Worth settling before the commit.

### A6. N3's definition.

**Entrants are dropped.**
- As written, a stock not in the top 200 three months earlier has no rank and is out of the choice set.
- That drops the most extreme climbers, the new entrants, which may be exactly the attention cases.
- An alternative that reads no closed data: count "not on the list three months earlier" as rank 201.
- I kept the lead's text.

**"This month".** I read it as m+1, the month the position is held, whose rank is known at ME(m). The lead's "the
ranks are known in advance" suggests this reading. Please confirm.

### A7. N2 may often be idle.

- It needs two pressured sectors in a week. My guess is that it is active in a quarter to a third of weeks.
- At equal capital, a tenth of the book then sits in T-bills most weeks.
- Breadth (e) would exclude a published signal that is idle at most decisions. N2 is the lead's idea and stays.
- A count from positions only, before the commit, would show how idle it is.

## B. Readings the card made (its "Choices"), for the lead to confirm

- **SE05's score** (Choice 17), (predicted dividend - trailing dividends / 12) / price, is my construction.
  - A yes-or-no score would fill both fifths from ties, ordered alphabetically by key.
  - It would also make the legs differ in dividend yield.
  - My score keeps both legs among dividend payers, so only the timing differs between them.
- **SP06's sequential sort** (Choice 12). The first stage is twice the leg size, capped at half of N.
- **SP12's scaling** (Choice 13): the month's residual sum over the window's residual standard deviation times
  sqrt(n).
- **SP27's 49-week reference** (Choice 16) is UNVERIFIED. Volumes are put on one share basis with the split ratios.
- **The window rules** (Choice 7): 168 of 252 sessions and the first bar on or before d-252; calendar months with two
  thirds present.
- **The 50-key minimum choice set** (Choice 9). It is expected never to bind.
- **Neighbour 1** (Choice 31). The lead's text is "inverse trailing 12-month realized vol of its own past returns". I
  measure volatility only over the sessions the sleeve was invested, need 63 of them, keep equal shares until every
  sleeve has an estimate, and use paper returns before costs.
  - Measured over all sessions, N2's cash weeks would give it a share several times the others'.
- **Neighbour 2** (Choice 32). At terciles, 2 x ceil(N/3) exceeds N/2, so the winner and loser groups would overlap.
  Hence the cap at half.
- **post_publication_from = S*** (Choice 26).
  - So G6 repeats G2's stretch.
  - A date based on publication rather than sample would be 2020-01-01, after Lou, Polk and Skouras appeared in 2019.
    It would read only 2020-2021, which is G5's second half.
  - The gate is defined by the sample, hence S*.
- **Family forecast_combination.** G9 then counts H035, H036, H041, H042 and their neighbours.
- **The universe rule** is checked on each sleeve's legs, not on the netted book (Choice 21).
- **The order of the held-weight steps:** band, cap, Rule 201, halt (Choice 22).
- **The cost fallback, the 0.15 bp floor and the /360 accrual** (Choice 23).
- **The twin** (Choice 29).
  - Eligibility runs over the whole spell, with a fallback to the start only. It uses future membership, which is
    harmless for a null and symmetric with the real picks, which are in the choice set at every decision of their
    spells by construction.
  - Twin spells never merge.
  - The seeds `[43, ...]` are arbitrary fixed numbers. Change them now if the lab has a seed convention, never after.
- **Header fields.**
  - `'null': custom`: the parser knows only shift, custom, paired_night_day, n/a and stock_swap.
  - `engine: stocks_ls` and `strategy: ls_stock_stack` do not exist yet.
  - Set `registered` to the commit date if it differs from 2026-12-12.

## C. Open for the build (not the card's decisions, but needed before the run)

1. **A new engine, `stocks_ls`.** It needs:
   - signed weights;
   - the borrow fee and the T-bill charge on shorts, in night segments;
   - Rule 201 at the opens;
   - stopped trading for shorts;
   - trades counted by sign;
   - a gross check that allows gross above 1 only through halted keys;
   - the cost table with the nearest-year rule to 2021.

   The long-only engines stay unchanged.
2. **G0 on the daily path.** The stock leak test works on bars (CONVENTIONS-STOCKS 3). A daily version is needed. It
   must corrupt the fund columns and rf, leave U, rank and sector alone, and check the targets rather than the
   execution constraints.
3. **Compute for the noise test.**
   - It is 200 chance stacks x 200 twins, about 40,000 stack runs, plus the counted run's 200 twins and four
     neighbours.
   - At 1 to 5 seconds a run, that is 11 hours to more than 2 days.
   - The stock-gates ruling used 100 twins a rule "for the calibration only". The lead's decision says 200. Any
     reduction needs the lead's word before a run.
4. **The noise test will pass easily, and that is expected.**
   - A chance stack is exchangeable with its own twins, so G3 passes about 5% of chance stacks by construction (10 of
     201 at p <= 0.05).
   - G2, G4 and G5 will fail most random long-short stacks, because they lose their costs.
   - So the test checks the generator and the gate code. It is not a strong calibration.
5. **Data checks before the run** (no result read):
   - the B001 volume-scale check at XLF on 2016-09-19, and for the lockbox the sector funds' splits of 2025-12-05;
   - the auction table's coverage of the window's keys, and how many fall back;
   - the number of keys without a sector each month;
   - that the N < 50 rule never binds;
   - N2's active weeks;
   - the netted gross.
6. **The shadow bot's universe.** The top-200 list for live months depends on the member list, which ends 2026-08-18
   (bank W003). The bot inherits D09's limit.

## D. Check dates for the tester (from the card; to be verified by code)

- **D\* and S\*:** D* = 2017-01-31 and S* = 2017-02-01. Every monthly sleeve is first live at 2017-01-31 because of
  the 252-session beta; N2 at 2017-01-06.
- **The window:** 1,239 sessions, split 734 + 505 for G5's halves. There are 59 monthly decisions and about 258
  weekly ones.
- **Each signal's own first value, without the beta:**
  - SP06 2017-01-31;
  - SP11 about 2016-05-31;
  - SP12 2017-01-31;
  - SP15 and SP19 2016-03-31;
  - SP27 and SE05 2016-12-30;
  - N1 2017-01-31;
  - N2 about 2016-05;
  - N3 2016-06-30.
