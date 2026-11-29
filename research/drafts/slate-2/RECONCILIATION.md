# Slate 2: choices made in the code where a draft left one open (PAPER, nothing run)

Written 2026-11-29 by the implementer. The drafts are unchanged. Code: `qlab/strategies/slate2.py` (S01 to S06, S08),
`qlab/intraday/rules_c.py` (S07, S09). One bullet per choice.

Drafts as committed: read again after the lead's note (commit d97e553, then d1ead7c). The only change since the first
reading is the README's addendum on S01's QQQ neighbour; no rule text changed, so nothing in the code changed for it.

## All drafts
- S07 and S09 ("Terms", citing conventions 1.3): the code follows version 1.5 (1.4 tie rule, 1.5 flag); the drafts' own
  rules are unchanged.
- Calendar mapping (S02, S04, S06, S08): sessions, positions and "the session before" come from the whole exchange
  calendar, not from the panel's own first row, so a panel that starts late counts from the same dates and the session
  before an announcement still counts when the announcement is not yet in the panel.
- Weights are float 1.0 (or 1/18 etc. for S05); a held first session of a panel has no night return and the engine
  zeroes that weight as for every daily card.

## S01 (expiration_morning_drift)
- README "Releases on closed days" does not apply. F is `cal.opex_days` as the Rules section says; on a Good Friday
  expiration F is the Thursday, and the twin's pool then uses Thursdays (the weekday of the trade's own F).
- Twin, "the pool of year y": drawn without replacement within each (year, weekday of F) group, because the pool
  depends on the weekday. If a pool were smaller than the trades, the twin takes the whole pool and logs it (never
  happens in real years).
- Twin, "scheduled CPI or Employment Situation release session": the session whose date equals a release row's date
  with `scheduled` not 0 (no Good Friday mapping, which S01 does not mention). "Option-expiration session" means every
  expiration in the panel, whatever `months` is.
- Twin, "previous session is the previous calendar day": the panel's first session is never in the pool.

## S02 (fomc_cycle)
- `weeks` accepts any non-empty list drawn from 0, 2, 4, 6 (the header's two settings are [0,2,4,6] and [2,4,6]); week w
  is days 5w-1 to 5w+3, which gives the draft's 9-13, 19-23, 29-33 and, for week 0, "j = 1 or k in 0..3".
- Position: the draft's "bought in the closing auction of s-1 (if not already held)" is night and day weight 1 on each
  held session; consecutive sessions are one trade by construction. No custom twin (the draft says `shift`), so
  `null_weights` returns None.

## S03 (post_fomc_bond_drift)
- Pool and signal: an announcement is usable only if the panel has a session before and after it (r_A needs the
  previous close; a window needs A+1). A missing or zero return is off.
- Touching windows: the draft says "overlap or touch ... the weights are their union and they form one trade". Taken
  literally as the union of the weights. A window that starts the session after another ends leaves night[A'+1] at
  zero (night weights start at A'+2), so two such windows would be two trades; the draft says this cannot happen with
  scheduled meetings.
- Twin: "the N_y scheduled announcements of year y in the test" are those with a previous and a next session in the
  panel; n_y is the number of the rule's windows that start in year y. Windows that run past the panel's end are cut
  at the last session, as for the rule.

## S04 and S08 (pre_release_run_up)
- `reports` accepts "CPI,EMPSIT", "CPI", "EMPSIT" or a list; unknown names raise (as `MacroEventDay`).
- A release date D beyond the last session of the calendar, or before the first, is skipped.
- Weights are exactly the draft's: exit open: day[s] = run-up, night[s] = run-up or N(D); exit close: night[s] = run-up
  and not a release night of the set. With lead 5 the run-up is the five sessions ending with P(D), whole-calendar.
- Twin: a trade is a run of consecutive held segments of the strategy's own weights (so with lead 5 joined run-ups
  are one long trade, as the draft's definition says). "Start session" keeps the shape and the segment kind (night or
  day) the run starts with. The twin is placed in the same calendar year as the start of the strategy's trade.
  "Ordinary": not N(D) of any CPI or payrolls row with `scheduled` not 0 (N(D) mapping, so a Good Friday release marks
  the Monday), not in a run-up R(D) of the strategy's own calendar, not a scheduled FOMC session.
- Twin, "without replacement": a start already used is a conflict and is redrawn under the same 100-try limit
  (equivalent to drawing without replacement, since two trades may not overlap or touch). "Touch" means one trade's
  last segment is immediately before the other's first.
- Twin, skips: if no ordinary start exists, or 100 draws fail, that trade is skipped and one warning per call is
  logged with the count. With lead 5 (the neighbour) the runs are long and ordinary sessions scarce, so many trades
  are skipped by the draft's own definition; on synthetic 2000-2008 panels about three quarters of the lead-5 exposure
  is lost in the twin. That is a property of the draft's twin, not tuned.

## S05 (sector_52_week_high)
- Ties in the ranking: exact equality of nearness, broken by the order of `sectors` (stable sort).
- A cohort ending in a month that is not in the panel runs to the panel's last session.
- Twin: only months with a defined real pick get a random pick (a month with no pick stays in cash, as in the rule).
- `benchmarks: [SPY]` in the draft's header is a card setting for the runner (alpha); the class's `symbols` are the nine
  funds only.

## S06 (pre_fomc_bond)
- Twin: draws are without replacement within (year of A-1, month-end status). Twin trades are not forbidden from
  touching (the draft does not say so), so two drawn sessions on consecutive days would merge into one trade; with
  exit `open`, s and s+1 drawn together share a night. This is rare and left as written.
- Twin, "scheduled CPI or Employment Situation release session": the release date's own session (no N(D) mapping), as in S01.
- Month-end status is `cal.month_positions` from_end <= 3, on full calendar months.

## S07 (round_number_break)
- Flat (draft: "if flat"): the fund must not have been held in minute m-1. A cross at the end of the last held minute
  (the minute before the scheduled sale) is therefore "while holding" and opens nothing; the earliest re-entry is the
  minute after the sale.
- Which level opens the trade when one minute jumps through several levels: the trade counts as opened by every level
  crossed in that minute (all are then used up for the day). The draft says each is crossed and only one trade results.
- Ties (the lead's note on conventions section 2): S07's levels are fixed multiples of the grid and use no other
  day's prices, so section 2's tolerance does not apply and comparisons are exact: strictly below then strictly above.
  Levels are whole cents divided by 100, which is the same double as the printed price, so a print exactly on a level
  (including a twin level) is a tie and not a break.
- Twin offsets: whole cents from 51 to grid-51 whose distance to the nearest multiple of 50 cents is at least 10
  (248 values for $5, 558 for $10); one offset per call, drawn evenly.
- `grid` must be a whole number of cents; `last_entry_minute + hold_minutes` must be at most 389 (the sale is inside the
  session), which all three header settings meet.

## S09 (prior_day_low_bounce)
- "Yesterday" is the previous row of the panel, whatever its length (the draft says "the previous session"); the
  stripe window is the previous `stripe_sessions` full-length sessions.
- gamma is one pooled average of |P[k] - P[k-1]| over every minute after each session's first trade (minutes with no
  trade add a zero), not an average of per-session averages. "At least 15 of the 20 sessions exist": a session counts
  when it has at least one such minute; the same share (3/4, rounded up) is used for other window lengths.
- Ties (conventions section 2): a price within one part in ten million of Y + gamma or Y - gamma counts as equal to it.
  So "open above the stripe" needs o[f] > (Y+gamma)(1+1e-7), a touch is l[t] <= (Y+gamma)(1+1e-7), "did not close
  through" is P[t] >= (Y-gamma)(1-1e-7), and a break is P < (Y-gamma)(1-1e-7).
- The ex-dividend flag (README gap 1): the rule reads `known["ex_dividend_or_split_<SYMBOL>"]` (new, panel version 1.5)
  and also stands aside when `split_factor` differs from the previous session's, as the draft says. A flag that is NaN
  (no daily row) or missing from the panel stands the rule aside, or raises for a missing key: it never trades on an
  unknown.
- Break exit: P[k-1] is checked from k-1 = m (the first held minute's own close) onward, as "k > m" says.
- Twin: the stripe, gamma and the stand-aside days are the real ones; only the level Y' = Y + s u R replaces Y; days
  with R undefined stand aside. One sign (coin below one half is plus) and one fraction per call.

## Lead's note (2026-11-29): the twins of the five-session neighbours

The independent tester found the same thing the implementer did: under S04's and S08's own twin definition
("every session the trade touches must be ordinary"), about half the trades of the `lead` 5 neighbours cannot be
placed (1994 to 2021: 286 to 291 of 564 for S04, 289 to 294 of 663 for S08), so those twins hold SPY about half as
often as the rule. Under the daily runner this never enters a gate: neighbours are evaluated with `full=False`
(`qlab/research/runner.py`, `evaluate`), which computes no twins; the twin test (G3) runs on the baselines, whose
twins place every trade. If a neighbour's twins are ever computed by hand, this bias must be stated beside them.
