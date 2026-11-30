# Reconciliation: how the league-4 drafts were read into code (`qlab/stocks/rules.py`)

Written 2026-11-29 by the engine's builder, before any league-4 rule was run on returns. Paper trading only. The
drafts (D01 to D05, with this folder's README and the lead's addendum) are the specification; where a sentence could
be read two ways, the code takes the reading that can only make a rule's results worse (or trade less), never better,
and says so here. The builder's tests are `tests/test_league4_build.py`: each run is compared with a slow copy written
from its draft's text, and every baseline and neighbour passes `qlab.stocks.leak.check`. The independent tests from the
drafts alone are in `tests/test_league4_spec.py` (not read by the builder). The second tries, D06 to D08, were added
later the same day and have their own section below.

`make(strategy, params)` builds a rule from a draft's `strategy` field; the runner's `slate()` merges a neighbour's
params over the baseline's, so a neighbour replaces only the keys it names.

## For all the drafts

- **G1. L(d) and P(d,k)** are the drafts' own: L(d) = `close_bars()[d] - 1` (bar 11 of 13, bar 5 of 7), and P is the
  last finite close in bars 0 to L(d).
- **G2. Bar length.** Each rule takes `bar_minutes` from its params and refuses a panel of another bar length (a
  15-minute panel would move the 15:30 price), so a run cannot silently use the wrong panel.
- **G3. Sizes and timing.** 1/20 a position (D04: 1/picks); W[d+1, b] = N[d] for every bar of the next session, so a
  close-to-close rule holds through the next session; nothing is held in the panel's first session's bars.
- **G4. Session counts** ("d + 5", "ten sessions") are counted in the panel's sessions. A holding whose exit session
  falls after the panel's last session stays held to the end.
- **G5. Ties** go to the key's name (ascending); fund ties go in the order XLB to XLY.
- **G6. Missing data** is never filled in: a key with any missing input is not eligible that session, and a NaN flag
  in `known` counts as neither 0 nor 1 (so it never qualifies a trade). Both can only remove trades.

## D01 and D05 (residual reversal)

1. **The beta's window** is the 120 panel sessions before the first session of the month. When that first session is
   not on the panel (a panel that starts in the middle of a month), the beta is undefined for that month. On the
   round's panel, which starts on 2016-01-04, this never happens; it only affects the look-ahead test's short
   panels, where it can only remove trades.
2. **The month's sector fund** is `sector` on the month's first session (the field is fixed for the month).
3. **"e(d,k) defined"** means R, the fund's R_f and the beta are all finite: a key whose fund has no 15:30 price that
   session is not eligible.
4. **The raw neighbour (D01.n1, D05.n1)** keeps the same eligible set, beta and residual included, and only ranks on
   the raw return.
5. **Renewals.** The four picks are drawn from keys not held with an exit after today. A pick whose exit is today is
   renewed (its exit moves five sessions on) with no trade; a pick not held is bought.
6. **The stress neighbour (D01.n3).** The median is over the VIX closes on the panel in the 252 sessions d-252 to d-1
   (at least 60 of them), and the previous close must be strictly above it. On other sessions there is no pick and no
   renewal, so positions run to their exits (as the draft says).
7. **The rising-sectors neighbour (D01.n4).** A fund's 21-session return runs from the close of d-21 to 15:30 (20 full
   sessions and today), the four highest finite values qualify (ties in fund order), and a key without a sector is
   never eligible.
8. **D05's `component`** accepts only `trading_hours`; its betas are D01's (total returns), its signal uses
   same-session price ratios only.

## D02 (two-session RSI pullback)

1. **The index.** T is 1 before the first session (so the first session's change is measured from 1) and is carried
   over a session with no return.
2. **"Any of the five values in A5* missing"** happens when T* is missing (no 15:30 price, or no open or night that
   session) or the panel has fewer than four earlier sessions; then only the ten-session exit applies.
3. **The RSI** runs Wilder's recursion with n = 2 from 0 at the panel's first session (the draft: "start at 0"). Its
   value depends on the panel's start only by a factor of 2^-80 after 80 sessions.
4. **History and averages** are as written: r finite on the 199 sessions d-199 to d-1 and a 15:30 return today; both
   averages include T*.
5. **Places.** Free places are counted after the session's sales; a key sold at a close is not bought again at it;
   the most volatile first, unknown volatility last (the twin's 60-session sample standard deviation).
6. **The opens neighbour (D02.n2).**
   - Its entry conditions at the close of d are the baseline's on true closes, U[d] = 1 included, and the purchase at
     the open of d+1 also needs U[d+1] = 1. Requiring both is the stricter reading.
   - Its exit test at the close of d1 needs a true close that session (a finite return); otherwise only the time exit
     applies.
   - Its volatility ranking at the open of d+1 uses the 60 sessions before d+1 (d-59 to d), all known at that open.
   - The time exit sells at the open of the eleventh session after the signal (ten sessions held). A key sold at an
     open is not bought again at it; places are counted after that open's sales.
7. **IBS (D02.n3).** Hi and Lo are the highest high and lowest low of bars 0 to L(d); the condition is strictly below
   0.25; Hi <= Lo or a missing value disqualifies. The opens neighbour with an IBS condition is refused (no draft asks
   for it).

## D03 (dividend run-up)

1. **j\*** is the latest session up to d with a dividend on the panel; the quarterly-cycle test counts sessions from j*
   to the ex-date d+5.
2. **The higher-yield half (D03.n2).** The median is over keys with U = 1, a 15:30 price, a finite yield and a dividend
   within the 252 sessions d-251 to d; "at or above" is >=.
3. **The lead** may not exceed 5 sessions (the read-ahead limit); a larger value is refused.
4. **A key sold at its exit close** is "not held" afterwards, as step 1 then step 2 say; the cycle test makes buying it
   again at that close impossible in practice (its last dividend would be five sessions old, not 50 or more).

## D04 (night winners at night)

1. **The window** counts nights before the panel's first session as missing, and the 95% rule decides. So the
   one-year neighbour (D04.n1) can make its first pick when 240 of its 252 nights exist, in December 2016 on the round
   panel, before the "January 2017" the draft estimates. Starting later would remove trades only from the history part
   of no consequence; the draft's definition is followed as written.
2. **⌈0.95 × window⌉** is computed with a guard against floating-point error: 20 of 21, 240 of 252, 5 of 5.
3. **"Session d+1 exists"**: no pick on the panel's last session.
4. **The ex-date test** needs `known["exdate"][d+1] = 0` exactly.

## D06 to D08 (the second tries)

Written later on 2026-11-29, after the fund-price correction (`ENGINE-NOTES.md`, P15), on the drafts as committed. Items
G1 to G6 apply to all three. The three drafts are written closely and leave few real choices. Each reading below either
follows the text, or, where the text allows two readings, takes the one that can only remove trades. Tests:
`tests/test_league4_build.py` checks each rule against a slow copy (D06 and D07 on the synthetic panel; D08 on a longer
one, 430 sessions; D07 and D08 also on 440 real sessions), the look-ahead test, and the behaviours below.

### D06 (night winners over 252 nights)

1. **D04's class and D04's readings.** D06's params are D04.n1's: 252 nights, at least 240 of them present, 20 picks,
   ex-date nights skipped. So D06 runs D04's code, and its weights equal D04.n1's on any panel (tested). D04 items 1 to
   4 apply unchanged. On round 2's panel, whose nights start on 2016-01-04, every key has its full window from the first
   session of 2020.

### D07 (the standardized residual)

1. **σ1's sessions** are exactly the beta's J(m,k): the panel sessions among the 120 before the month's first session
   where both r and r_f are finite. They are found in the same pass as β, and nothing is filled in.
2. **u has no intercept,** as the draft writes it: u = r − β × r_f. Its sample standard deviation (n − 1 in the
   denominator) equals that of the regression's residuals, so this is the draft's text, not a choice.
3. **σ5 = √F × σ1,** with F = `formation_sessions` (5), fixed for the month together with β.
4. **Eligibility.** A key needs a finite β, a σ1 that is finite and above 0, a finite e and a finite z; otherwise it is
   not eligible that session. Each condition can only remove keys. On real data σ5 is defined wherever β is, so the
   eligible set is D01's, as the draft says. D07's first pick is on D01's first session (tested).
5. **Ranking.** z lowest first, ties by key name (G5). Everything else is D01's code path, renewals included, so D01's
   items 1 to 5 apply.
6. **Scope.** Only D01's class accepts `signal: standardized`. D05's class refuses it, because no draft asks for a
   standardized D05.
7. **Arithmetic.** σ1 comes from vectorized sums; the slow copy uses `np.std(ddof=1)`. They give the same weights on
   440 real sessions (2016-01-04 to 2017-09-29) and on the synthetic panels.

### D08 (the predicted dividend run-up)

1. **Dividend sessions** are the panel's sessions with `dividend > 0`, up to and including d, whatever U was (the
   draft: "They do not depend on U"). A dividend on session d itself is D1. The panel's dividends start on 2016-01-04,
   so a key needs four of them on the panel: no dividend before the panel's first session is assumed.
2. **The prediction** is p = D4 + 252 panel sessions (G4). The entry session is d = p − 10, that is d − D4 = 242. The
   cycle test is 50 ≤ p − D1 ≤ 75, with D1 to D4 taken as of d.
3. **The yield** Y uses j* = D1 and the splits after D1 up to d; a split field that is missing or not above 0 counts as
   1. A key without a finite Y is not a candidate. With a finite 15:30 price this never happens, so it cannot change a
   trade.
4. **Exits come first.** At the close of d a held key is sold if `known["exdate"][d+1]` is exactly 1, or if d is the
   tenth session after its purchase. A NaN flag never triggers the first exit; the cap still does.
5. **The panel's last session.** Nothing is sold on it (G4), the cap included, and nothing is bought, because there is
   no session d+1 to check. A trade still open there stays held to the end, as the draft says. On round 2's panel this
   is 14 trades.
6. **Candidates** need U = 1, a finite P, the entry day, the cycle test and a flag of exactly 0 on d+1 (a NaN flag
   blocks the entry, G6). They must be neither held after step 1 nor sold at this close.
7. **Places** are 20 less the keys held after step 1's sales. When there are more candidates, the highest Y goes
   first, with ties by key name.
8. **Settings.** `predict_from` accepts only `four_quarters_back` and `exit_at` only `last_cum_close`, the only values
   the draft defines. Any other value is refused, not guessed.

## What the runner should know

- **The seven round-1 runs that read a fund's bars must be run again** (`ENGINE-NOTES.md`, P15; `SIGNAL-COUNTS.md`,
  correction).
  - **The runs:** D01, D01.n2, D01.n3, D01.n4, D05, D05.n2 and D05.n3. Their round-1 results came from fund prices on
    the wrong scale. The other twelve runs are unaffected.
  - **The premise of D07 is gone.** On the corrected panel D01 renews 9% of its picks, not 86%. D07's premise is the
    renewals and the "same jumpy names", which `APPROVED.md` records. Whether D07 should stay D01's second try is the
    lead's call.
  - **What changed.** The fix is in `qlab/stocks/panel.py`, so the code fingerprint changes. The bar cache and
    `data_fingerprint` do not, so neither would notice the change by itself.
  - **A gap in the fingerprint.** `data_fingerprint` covers the keys' files, the top-200 table, the corrections table
    and the spreads, but not the 21 funds' daily files or one-minute files, which every panel reads (`ref`, the sectors,
    SPY). A changed fund file would not change it.
- **Round 2's slice starts with no position, and a position carried in from the history breaks it.**
  - **How.** `run_scored` cuts the panel at the scored start and keeps the rule's weights from there on. A position
    bought in the history and still held at the first scored session then looks like a purchase at the official open
    of that session. It is charged the open's cost and does not earn the night before. Where the key left the universe
    at the turn of the month, the engine refuses the slice.
  - **Which rules.** D07 carries 20 positions into 2020-01-02, and two of them (LYB, ROST) have U = 0 that day. So
    D07's round-2 run stops with "entering outside the universe" as the runner stands. D08 carries 10, all in the
    universe, and passes; D06 carries none. Round 1 never met this, because its history had no universe.
  - **The builder's suggestion: start the scored slice flat.** Drop every run of weight that began before the scored
    start from the scored weights, until it ends. Round 2 then holds only what it bought in round 2, and nothing is
    invented at an open. D07 would start with 4 positions and fill to 20 over five sessions; D08 would lose 10 trades.
    The counts of trades bought in round 2 are in `SIGNAL-COUNTS.md`: 1,891 for D07, 903 for D08. Both are well above
    300.
  - **The other ways.** Exempt the first bar of a slice from the universe check, and say whether a carried position
    pays the open. Or start the slice at the last history close. Each changes what round 2 measures, so it is the
    lead's choice. The runner is not changed here.

- (Resolved since.) `data_fingerprint` did not include the corrections table
  (`data/reference/sp500/action_corrections.csv`); it does now, and a panel records the table's version in
  `meta["corrections_sha"]` (and `corporate_actions` in `attrs["corrections_sha"]`).
- For D01, D02 and D05 the look-ahead test's 80-session short panels are too short for the 120-session beta or the
  200-session history, so most points fall back to the 400-session panel (correct, slower).
