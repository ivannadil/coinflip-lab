# Reconciliation: how the five league-4 drafts were read into code (`qlab/stocks/rules.py`)

Written 2026-11-29 by the engine's builder, before any league-4 rule was run on returns. Paper trading only. The
drafts (D01 to D05, with this folder's README and the lead's addendum) are the specification; where a sentence could
be read two ways, the code takes the reading that can only make a rule's results worse (or trade less), never better,
and says so here. The builder's tests are `tests/test_league4_build.py`: each run is compared with a slow copy written
from its draft's text, and every baseline and neighbour passes `qlab.stocks.leak.check`. The independent tests from the
drafts alone are in `tests/test_league4_spec.py` (not read by the builder).

`make(strategy, params)` builds a rule from a draft's `strategy` field; the runner's `slate()` merges a neighbour's
params over the baseline's, so a neighbour replaces only the keys it names.

## For all five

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

## What the runner should know

- `qlab/research/league4.py`'s `data_fingerprint` does not include the corrections table
  (`data/reference/sp500/action_corrections.csv`), and `cards.code_sha()` does not mark the table as a dirty change;
  a panel now records it in `meta["corrections_sha"]` (and `corporate_actions` in `attrs["corrections_sha"]`), so the
  runner can add it to its fingerprint.
- For D01, D02 and D05 the look-ahead test's 80-session short panels are too short for the 120-session beta or the
  200-session history, so most points fall back to the 400-session panel (correct, slower).
