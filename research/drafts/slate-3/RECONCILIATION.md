# Slate 3: choices made in the code where a draft left one open (PAPER, nothing run)

Written 2026-11-29 by the implementer. The drafts are unchanged. Code: `qlab/strategies/slate3.py` (T01 to T08).
Tests: `tests/test_slate3_build.py`. One bullet per choice. T09 is AWAITING_DATA and not built.

## All drafts
- Registration (code, not a draft): `slate3` is imported from the bottom of `slate2.py`, which `incubator.py` already
  imports at its bottom. Importing slate3 from `incubator.py` directly fails when `slate2` is imported first (slate3
  needs slate2's helpers), so `incubator.py` is unchanged and all three import orders work (tested).
- Calendars (T03, T04, T05, "Rules"): paydays, tax dates, settlement days and "the session before" are computed on the
  whole exchange calendar, as in slate 2, then mapped onto the panel. A panel that starts late counts from the same
  dates; a window that begins before the panel is cut at the panel's start, not dropped.
- Weights are float 1.0 (1/top for T08, 0, 0.5, 1 for T07). A held first session of a panel has no night return and the
  engine zeroes that weight, as for every daily card.
- Twins without replacement: where a pool is smaller than the number of trades, the whole pool is used and a warning is
  logged (as slate 2). With real calendars this does not happen.
- "Scheduled FOMC, CPI or Employment Situation session" in a twin: the session whose date equals a row with
  `scheduled` not 0 (`load_fomc_dates`, `load_macro_dates`), with no Good Friday mapping, as in slate 2.

## T01 (risk_control_relevering)
- "Rules", `sigma`: the larger of the `windows` figures; if any one window holds a missing return, sigma is undefined
  (not the other window's value). The first return of a panel is missing (no earlier close), so with lag 1 the first
  defined sigma is on the panel's 41st session, as the draft's "40 returns before t".
- E when sigma is exactly 0 is the cap (target / 0 is infinite, then capped). F >= threshold is an exact comparison.
- "Coin-flip twin": twins are drawn one trade at a time in date order. "Without replacement" also holds in the
  nearest-five fallback (used sessions are excluded from it). Sessions where F or sigma is undefined are not in any
  pool. The strategy's own trade sessions are excluded (already true of |F| < 0.01 for the thresholds in the header).
  A trade with no candidate at all is skipped and logged.

## T02 (foreign_night_after_us_fall)
- "Rules", z(t) = d(t) / s(t) is not centred (the draft's formula), and a spread of exactly 0 gives no signal.
  `z_entry` must be negative; `lookback` at least 2.
- Held night is night[t+1] of the foreign fund only; the signal on the panel's last session has no next night and
  holds nothing. SPY's own weights in the rule are always 0 (SPY is read, and held only by the twin).
- "Missing values": a missing d(t) or any missing value in the 60-session window gives no signal for t; the window is
  the 60 sessions t-60 .. t-1.
- Twin: one independent fair coin per trade (EFA or SPY), on the same night.

## T03 (mid_month_payday)
- "Rules", I always follows P on the whole calendar. A month whose I lies beyond the end of the calendar is dropped.
- Twin, "first three or last three sessions of their month": `cal.month_positions` from_start <= 3 or from_end <= 3
  (full calendar months). "An I session of the rule" means the base I session of each month in the panel (not the second
  session of hold_sessions 2).
- Twin, groups: (calendar year of I, weekday of I). With hold_sessions 2 only the drawn session is tested against the
  pool conditions; the next session is held whatever it is, and two draws that touch merge into one longer trade.

## T04 (tax_date_settlement_window)
- "Rules", `dates: individual_and_corporate` is the union listed in the draft: January, April, June, September and
  December (five a year); `corporate` is April, June, September and December.
- The settlement lag s is read from the date of T (the tax date), as the draft says. The window is the s sessions ending
  with T plus `extra_sessions` more, night and day weights on each.
- Twin, month M: the calendar month (and year) of T. "At least four sessions from the start and the end of the month":
  the window's first session has from_start >= 5 and its last has from_end >= 5. "Outside the rule's window": no session
  of the twin window is held by the rule. The twin window must lie inside the panel. If no start qualifies, the
  scheduled-event and option-expiration condition is dropped for that trade and one warning per call gives the count of
  such trades; if still none, the trade is skipped and counted in the same warning.
- The twin keeps the rule's full window length even when the rule's window is cut by the panel's start.

## T05 (vix_settlement_day)
- "Rules", `first_year` keeps every W whose own calendar year is at least first_year. `hold_sessions` must be 1 or 2.
  With 2, the next session is the next session of the whole calendar; if it is past the panel it is cut.
- Twin, "settlement days": every computed W on the calendar, including those before first_year. Groups: (calendar year of
  W, weekday of W), so a Tuesday W draws from Tuesdays.
- Twin with hold_sessions 2: the drawn session's day, the next session's night and day; only the drawn session is tested
  against the pool conditions.

## T06 (lunar_new_moon_window)
- "Rules", N(k) is computed for k from -250 to 1500 (about 1979 to 2121), more than the calendar needs. The instant is
  taken to the microsecond; the New York date is the date of that instant in `America/New_York`.
- "Within `half_width_days`" is inclusive on both sides, by calendar date. A session is in if its date is in the window,
  whatever the weekday. `half_width_days` may be 0 or more.
- Twin: `shift`, so `null_weights` returns None and the runner uses the generic shift twins.

## T07 (cross_asset_vote)
- "Rules", s2 (the rate member) uses only month-ends inside the panel: it needs `bill_months` (12) earlier month-ends of
  the panel's RF series. The runner's panel starts on 2002-07-30, so the first eleven decisions (August 2002 to June 2003)
  cannot compute it and, by the draft's "a member that cannot be computed counts as 0", have s2 = 0: the stock weight is
  at most 0.5 until the decision at the end of July 2003. The draft's text implies earlier rate history; the class cannot
  see it. This lowers the stock weight in that first year and is not tuned.
- A decision exists from the panel's second month-end (the first month with an earlier month-end to measure from); the
  first holding is the month after it (September 2002 on the real panel). Earlier sessions are cash. A missing credit
  close later in the panel counts as s1 = 0 (the decision still exists).
- A month-end that is the last session of the panel makes no decision (nothing can be held after it).
- s1 is strictly above 0 (a zero return is 0). The rate test is `RF(M) <= mean of the previous 12 month-end values`,
  on exact floating-point values (the mean excludes M itself).
- `alternative: cash` leaves 1 - w in cash (bond weight 0). The class lists SPY, IEF and LQD as symbols (LQD always 0),
  so the test starts when all three have data, as the draft says.
- Twin, "that year's months": the calendar year of the decision month-end (the month the vote is cast, not the month it is
  held); each year's weights are dealt by one random permutation. Only decisions that can be held take part.

## T08 (sector_combination_forecast)
- "Rules", `first_refit_year` 2003 means forecasts in year Z use the refit of December Z-1 for every month of Z,
  December included, starting with January 2004 (first holding February 2004). A panel with no refit December before a
  month-end has no forecast for it.
- Month returns and refit months come from the panel's own month-ends. The first full month is the second month-end of
  the panel (January 1999 on the real panel, which starts 1998-12-22); the first refit has 59 pairs per line.
- `rolling60` uses the last 60 target months ending with December Y; where fewer than 60 exist (the first refits) it uses
  all that exist.
- OLS: a line needs at least two pairs and a non-zero spread in x; otherwise it has no coefficients. The forecast is the
  mean over all nine predictors, so it is undefined for every sector if any one of the nine lines or last-month returns
  is missing; that month is cash. (The draft says "a sector with no forecast cannot be picked", and the sum is over
  all nine.)
- If fewer than `top` sectors have a forecast, those that do are held at 1/top each and the rest is cash.
- Ties: the order of `sectors` (stable sort).
- Twin: every month with a real pick gets `top` sectors drawn uniformly without replacement; months with no real pick stay
  cash, so the holding dates and weights are the rule's.
- The planted look-ahead (the same model fitted once on the whole sample) is a subclass in the test file that overrides
  only the fit step; the class itself has no switch for it.
