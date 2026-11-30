# Clean-room audit: league 4, D08 (predicted dividend run-up), round 2

Written 2026-11-29 by the independent auditor. Paper trading only. Scored sessions 2020-01-02 to 2021-12-31 (505),
history from 2016-01-04, starting flat. There are three audits of the same rule, one per run of round 2:
- **under conventions 1.6**, the current run (below);
- **under 1.5**, the second run, now withdrawn;
- **under 1.4**, the first run, now withdrawn.

The two older audits are kept further down, unchanged except for headings and the paths of the lab's files.

Files in `research/audits/`:
- `league4_D08_round2_cleanroom.py`: the rebuild for all three versions. `--compare` reads the lab's files.
- `league4_D08_round2_cleanroom.json`:
  - holds `under_1.4`, `under_1.5`, `under_1.6`, `changes_1.4_to_1.5` and `changes_1.5_to_1.6`;
  - saved before the 1.6 run's files existed (22:28:01 PST), sha256
    `03e8b4b4ead971c2802c8a632989643189009dbf3e1b856f03e6b91ec85519c7`;
  - the `under_1.4` block's content is unchanged: canonical sha256 `43d377c7...`, as in the first file
    (`e0371608...`);
  - the `under_1.5` block (canonical sha256 `3133f6e4...`) was checked equal to the second file's block
    (`bfc827f7...`) before that file was overwritten.

## Under conventions 1.6 (third audit)

### Verdict under 1.6

**No mismatch.** My rebuild matches the 1.6 run to floating-point precision on every number:
- trades are equal (903);
- the mean net excess is 25.694171% a year on both sides (a gap of -3.9e-16);
- t is 1.6861081 on both (-3.6e-15).

The daily series agrees on all 505 sessions to the CSV's rounding (at most 4.9e-12), 2021-10-25 and 2021-10-26
included. The one-day gap of the 1.5 audit is gone. Its cause, the fill on a day with a daily bar but no traded bar, is
now written into the page, and D08 no longer meets that case.

The match also shows that the engine reads the two choices that could have split us the same way I did:
- **The flag.** `known["exdate"]` comes from the event fields on a day without a daily bar. With NaN flags D08 would
  have 897 trades and 25.26%.
- **The cash rate.** A carried weight's night pays it. Without it the mean would differ by 1.3e-6 a year.

Suggested wording for the page: state that `known["exdate"]` is read from the events on every session. The drafts and
`RECONCILIATION.md` speak of NaN flags, which is how my earlier audits read it.

**The verdict question from the first audit stands.** D08's t of 1.686 is below its own 2.0 hurdle; `round2.md` still
shows no t column; and per the notes of the first run, the owner requires each draft's own t hurdle in the final.

### Comparison with the 1.6 run (`research/reports/league-4/round2.json`, row D08, and `round2_daily.csv`, column D08)

The run used code fb80719 (2026-11-30 06:33:55 UTC). The files' sha256 are `46e007ec...` and `cf60be00...`, written
after my save.

| Quantity | Clean room (1.6) | Lab (1.6) | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| Sessions | 505 | 505 | 0 | | same |
| Trades | 903 | 903 | 0 | 2% | pass |
| Mean net excess a year | 25.694171% | 25.694171% | -3.9e-16 | 10% rel. or 0.10 pt | pass |
| Mean gross excess a year | 26.712959% | 26.712959% | -7.1e-15 | (same) | pass |
| Cost a year | 1.018353% | 1.018353% | 2e-18 | | same |
| Volatility a year | 21.924752% | 21.924752% | 3e-16 | | same |
| Sharpe | 1.171925 | 1.171925 | -3.3e-15 | | same |
| Newey-West t (5 lags) | 1.686108 | 1.686108 | -3.6e-15 | 0.15 | pass |
| Daily net series | 505 days | 505 days | correlation 1.0; largest gap 4.9e-12 (2020-05-14, CSV rounding) | | same |

The other reported fields agree:
- **Equal:**
  - returns: by-year +16.90% (2020) and +36.38% (2021); drawdown 31.89%;
  - trades: win rate 58.25%; average win +5.022% and loss -4.285%; expectancy +1.1366%;
  - holding: 8.659 nights and 120.866 segments held; 193 keys; exposure 77.42%;
  - top-5 share of P&L 0.235350; mean at double cost 24.675383%; 10 positions dropped at the start.
- **Close, from my different SPY file:** beta 0.77872 against 0.77871; alpha 6.969% against 6.966% a year (t 1.082
  against 1.082).
- **Not rebuilt:** the twin p, 0.024.

The 1.4 and 1.5 blocks still match their withdrawn runs as before: exactly under 1.4, and under 1.5 to the explained
5.1e-8 on 2021-10-25.

### My 1.6 numbers (saved before the run's files existed)

- Sessions 505. Trades 903:
  - 764 sold because the next session was flagged, 125 by the cap, 14 still open at the end;
  - RTN_20200405 was again ended by the stopped-trading rule.
- Mean net excess 25.694171% a year; gross 26.712959%; cost 1.018353%; volatility 21.924752%; Sharpe 1.171925;
  Newey-West t 1.686108 (gross t 1.753143). Exposure 77.42%; a position on 504 of 505 sessions.
- Against 1.5:
  - every trade, its dates and its total return are unchanged;
  - the daily net moves on 2021-10-25 (+0.000795) and 2021-10-26 (-0.000801) only;
  - the mean moves by -3.2e-6 a year and t by -2.8e-5.
- Variants (not deciding):
  - one day segment 25.4584% (t 1.6640);
  - costs doubled 24.6754% (t 1.6191);
  - rule restarted with free places on 2020-01-02: identical;
  - two other readings, see the choices below.

### What 1.6 changes for D08, checked by hand from the raw files

1. **Outage key-days.** Up to 2021 the test finds 1,182 key-days in the panel's keys, 119 of them in the universe, all
   on 2021-10-25. That matches the page.
   - The other 1,063 are outside the universe. They are mostly keys with no 15-minute file that year, on low-volume
     days around holidays, plus K_20251210 on 2018-03-26.
   - D08 reads and holds none of them.
   - VRTX 2019-10-21 and RCL 2020-03-13 have normal daily volume, so as in 1.5 only their bars are cleared.
2. **Twelve holdings are carried over 2021-10-25,** which no longer has a daily bar for them: BK_20260520,
   INFO_20220301, MS, AON, C, MET, ETN, NSC, PFE, PH, STZ and WFC.
   - **MS by hand.** Its 10-25 volume is 526,230 shares against a 20-session median of 9,230,263 (5.7%), and its only
     15-minute bar starts at 09:30. The 10-25 night earns 0 less the cash rate, 4.17e-6 (an IRX rate of 0.05% over 3
     calendar days, /360). The 10-26 night carries the move from the 10-22 close (101.80) to the 10-26 open (102.12):
     +0.314%. Over the two sessions the holding earns 103.47/101.80 - 1 = +1.640%, as before.
   - Each trade's total is unchanged; only its split between the two days moves. Under 1.5 the 10-25 day used a
     partial daily close.
3. **Six purchases at the 2021-10-22 close** (ETN, NSC, PFE, PH, STZ, WFC) have an outage on the next session.
   - The page defines `known["exdate"]` from the event fields, so their flag for 10-25 is 0 and the purchases stand, as
     under 1.5. INTC, the seventh purchase, is not affected.
4. **Item 2** (the fill on a day with a daily bar but no traded bar) no longer touches D08, because the 12 key-days have
   no daily bar now.
5. **Item 3** (a purchase at the close of a key's last real session) does not occur in D08.

### Interpretation choices added for 1.6

1. **The 20-session median** is taken over the 20 panel sessions before the day, real daily rows only. Zero-volume
   placeholders and sessions without a row are not counted; an earlier outage day's own low volume is counted.
2. **A carried weight** on a session without a daily bar earns 0 that day. Its night still pays the cash rate (section
   6: N x (night - rf_night) with a night of 0), and it counts in exposure. Events on a carried day are applied to the
   share basis of the next real night.
   - Without the cash rate on carried nights: 25.694300% (+1.3e-6 a year), t 1.686117.
3. **`known["exdate"]` is read from the event fields on every session,** a day without a daily bar included, as the
   page defines it ("1 when split != 1, dividend > 0 or spin_value > 0").
   - My 1.4 and 1.5 audits made the flag NaN on a day without a daily bar. That changed nothing then; the saved blocks
     are unchanged.
   - Under 1.6 that reading would block the six purchases of item 3, and the places they free would pass to other keys:
     897 trades, 25.2637%, t 1.6578.
   - This is the one choice here that moves D08 by more than 1e-5.
4. **A no-trade purchase** is one whose holding the stopped-trading rule would end at that same close. It is dropped:
   no cost, and not counted.

### Process record (1.6)

- **The 1.6 code came from the page's change list only.** I read no new `qlab/` code for it, and no file of the 1.6 run
  was opened before the save.
- **Earlier knowledge.** I already knew the engine's 1.5-era `fill()` fallback and zero-volume step from the 1.5
  audit. 1.6 writes the fallback into the page.
- **The save.** My JSON was saved at 22:28:01 PST, and a fresh run reproduces it byte for byte. The lab's
  `round2_runs/D08.json` appeared at 22:31 and its `round2.json` at 22:33.
- **After the save:** I compared the 1.4 and 1.5 blocks with `round2-withdrawn/` and `round2-withdrawn-1.5/` (unchanged
  results), then the 1.6 block with the new files.

## Under conventions 1.5 (second audit; the lab's files are now in `research/reports/league-4/round2-withdrawn-1.5/`)

### Verdict under 1.5

**No mismatch.** Every requested number is inside its tolerance by many orders of magnitude:
- trades are equal (903);
- the mean net excess is 25.694488% a year against the lab's 25.694486% (a gap of 2.5e-8);
- t is 1.6861364 against 1.6861362 (a gap of 1.7e-7).

The daily series agrees to the CSV's rounding (at most 4.9e-12) on 504 of 505 sessions. On 2021-10-25 mine is higher by
5.10e-8.

**That one-day gap comes from an ambiguity in the written rules, not a bug on either side.**
- Rule 1 of 1.5 creates key-days that keep their daily bar but have no traded bar. Twelve of D08's holdings have one on
  2021-10-25.
- Section 2 of the page defines bar fills only by trades: the bar's first trade, else the last earlier trade, else the
  first later trade. That leaves such a day undefined.
- The engine (`_fill_and_close()` in `qlab/stocks/panel.py`, read after my save) falls back to the official open. A held
  key's whole day, C/O - 1, then lands in the last bar.
- I fell back to the official close, reading the draft's "the engine fills it at the official close (engine notes P2)".
  The day then lands in bar 0.
- Each key's return for the day is the same either way; only the compounding of the bar segments across the day's 14
  holdings (12 of them without bars) differs.
- I computed the effect of the engine's booking before any re-run file existed: only 2021-10-25 moves, by
  5.097381916563393e-08. The re-run's per-rule file shows exactly that gap at full precision; the CSV shows 5.09738e-08.
- Suggested fix: add the engine's last fallback ("on a day with a daily bar but no bars at all, the official open") to
  section 2.

**The verdict question from the first audit stands.**
- D08's t of 1.686 is still below its own 2.0 hurdle, and `round2.md` still prints no t column and labels D08 "passes".
- Per `round2-withdrawn/round2-notes.md`, the owner has chosen to require each draft's own t-hurdle in the final.

### Comparison with the 1.5 re-run (then `research/reports/league-4/round2.json`, row D08, and `round2_daily.csv`, column D08; now in `round2-withdrawn-1.5/`)

The re-run used code f701432 (run 2026-11-30 05:56 UTC). The files' sha256 are `3a260a49...` and `bea18b96...`.

| Quantity | Clean room (1.5) | Lab re-run (1.5) | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| Sessions | 505 | 505 | 0 | | same |
| Trades | 903 | 903 | 0 | 2% | pass |
| Mean net excess a year | 25.694488% | 25.694486% | 2.5e-8 | 10% rel. or 0.10 pt | pass |
| Mean gross excess a year | 26.713269% | 26.713267% | 2.5e-8 | (same) | pass |
| Cost a year | 1.018353% | 1.018353% | 2e-18 | | same |
| Volatility a year | 21.924813% | 21.924813% | -1.9e-10 | | same |
| Sharpe | 1.171937 | 1.171936 | 1.2e-7 | | same |
| Newey-West t (5 lags) | 1.686136 | 1.686136 | 1.7e-7 | 0.15 | pass |
| Daily net series | 505 days | 505 days | correlation 1 - 1.4e-14; 2021-10-25: 5.1e-8; every other day at most 4.9e-12 (CSV rounding) | | explained |

The other reported fields agree:
- **Equal:**
  - returns: by-year +16.90% (2020) and +36.38% (2021); drawdown 31.89%;
  - trades: win rate 58.25%; average win +5.022% and loss -4.285%; expectancy +1.1366%;
  - holding: 8.659 nights and 120.866 segments held; 193 keys; exposure 77.42%;
  - top-5 share of P&L 0.23535; 10 positions dropped at the start.
- **Gap from the same one-day cause:** at double cost, 24.675707% against 24.675704% (2.5e-8).
- **Close, from my different SPY file:** beta 0.77869 against 0.77868; alpha 6.970% against 6.967% a year (t 1.082
  against 1.082).
- **Not rebuilt:** the twin p, 0.024 (0.036 under 1.4).

From 1.4 to 1.5 the lab's D08 moves from 25.42% to 25.69% and from t 1.668 to 1.686. My rebuild moves by the same
amounts (+0.274 points, +0.018). My 1.4 block still matches the withdrawn first run exactly (table further down).

### My 1.5 numbers (saved before the re-run's files existed)

- Sessions 505. Trades 903:
  - 764 sold because the next session was flagged, 125 by the cap, 14 still open on 2021-12-31;
  - RTN_20200405 was again ended by the stopped-trading rule.
- Mean net excess 25.6945% a year; gross 26.7133%; cost 1.0184%; volatility 21.925%; Sharpe 1.1719; Newey-West t
  1.6861 (5 lags; gross t 1.7532).
- Sessions with a position: 504 of 505. Average 15.5 positions; 77.4% of nights held.
- Variants (not deciding): one day segment 25.46% (t 1.664); costs doubled 24.68% (t 1.619); rule restarted with free
  places on 2020-01-02: identical.
- Against 1.4: trades +0, mean +0.274 points, gross +0.275 points, cost +0.0002 points, Sharpe +0.013, t +0.018.

### What 1.5 changes for D08, checked by hand from the raw files

1. **One candidate loses its 15:30 price (rule 1).** COF on 2021-10-25:
   - it is a signal day: 242 sessions after its fourth-latest dividend, and the cycle test passes;
   - its only 15-minute bar that day is 09:30 (open 168.21, close 168.21, 22,621 shares), and there is no bar from
     15:00;
   - its daily bar shows open 168.21, close 168.68 and 211,886 shares;
   - so under 1.5 it has no 15:30 price and is not a candidate. AAPL, the other candidate that day, is bought as
     before.
   - Under 1.4 COF was ranked on the stale 09:30 price (yield 2.85%) and bought. It lost 7.80% gross by its exit on
     2021-11-08.
2. **That freed place goes to LLY on 2021-10-29.**
   - That day has 10 candidates. Under 1.4, 6 places were free and LLY, 7th by yield (1.337%), was left out.
   - Under 1.5, 7 places are free and LLY is bought. It gains 3.09% gross by its exit on 2021-11-11.
   - SCHW, SHW and V are still left out.
3. **Twelve holdings lose their bars on 2021-10-25:** BK_20260520, INFO_20220301, MS, AON, C, MET, ETN, NSC, PFE, PH,
   STZ and WFC.
   - Their daily open and close are kept, so each day's C/O - 1 is unchanged. Following the draft's "the engine fills
     it at the official close", it is booked in bar 0.
   - That day's net moves by 5.1e-8.
4. **Nothing else changes.**
   - The daily net differs from 1.4 on 15 sessions, 2021-10-25 to 2021-11-12, all from items 1 to 3.
   - The first three trades (EOG, PNC, GD) and the history's 10 carried positions are as under 1.4.
5. **Rule 2 does not touch D08.**
   - Zero-volume daily rows up to 2021 in panel keys: 1,099 in 7 keys. BIIB 2020-11-06 is the only one inside the
     universe (no dividends). The others are CHK_20180318, DD_20170831, DOW, DXCM, LB_20210802 and SNDK_20160511,
     outside it.
   - No D08 candidate, flag check or holding falls on one.
   - No derived corporate action lies on one; deriving with or without those rows gives identical events.

### The 1.5 rule's counts up to 2021 (a check of my reading against the page)

The rule as read here, for 30-minute bars, finds:
- **2021-10-25:** 119 universe keys. 118 have only a 09:30 bar, and one has a daily bar but no 15-minute rows.
- **Before 2020:** VRTX 2019-10-21 (universe, last bar 14:45), and K_20251210 2018-03-26 (outside the universe, only
  a 09:30 bar).

These match the page ("2021-10-25: 119 universe keys ... one key-day in 2016-2019"). The rule as written also catches
RCL on 2020-03-13 (universe, last 15-minute bar at 14:45), which the page does not list. D08 neither reads nor holds VRTX
or RCL on those days.

### Interpretation choices added for 1.5

1. **Rule 1 for 30-minute bars.** A key-day keeps its bars only if it has a traded 15-minute bar starting at or after
   15:00 (12:00 on an early close), inside the session. A key-day with a daily bar and no 15-minute rows at all meets
   the rule too; it had no bars already.
2. **Fills on such a key-day.** Fills for bars 1 onward fall back to the official close, so a held key's whole day is
   booked in bar 0. If the engine books it in the last bar instead, only 2021-10-25 moves, by 5.1e-8 (computed before
   the re-run's files existed). This is the one point where my reading and the engine differ (see the verdict).
3. **Rule 2.** Zero-volume rows are dropped from the panel's daily bars: no fills, and the flag is NaN as on any day
   without a daily bar. Corporate actions are still derived from the daily file's rows, since section 1a is unchanged;
   the events are identical either way.

### Findings under 1.5

- **G1. The daily bars on 2021-10-25 also look partial for the 119 keys (a question for the lab; it does not affect D08).**
  - Against their own October 1-22 medians, their daily volume is 9.7% (the other 81 universe keys: 92%), and their
    high-low range 30% (92%).
  - Section 1.5 rule 1 keeps these daily opens and closes, so the closes may be morning prices.
  - For D08 this cannot change any trade's total. No D08 trade buys or sells an affected key at that close; its 12
    affected holdings were mid-hold, so at most return moves between 2021-10-25 and 2021-10-26.
  - A rule that trades at that close, or reads the close as a signal, could be affected.
  - The final's two 2022 days (2022-01-26, 2022-03-08) deserve the same check; I computed nothing after 2021.
- **G2. RCL 2020-03-13 meets rule 1 but is missing from the page's list** (see above).
  - Read after the save: the engine's `bars_stop_early()` (`qlab/stocks/panel.py`) uses the same test (no trade in
    bar n_bars - 2 or later, days with no bars included), so it catches RCL too.
  - This is a gap in the page's text only, and it does not matter for D08.
- **The 1.4 findings carry over.** F1 (D08's t of 1.69 is below its own 2.0 hurdle), F2 (beta 0.78) and F3 (the three
  doubtful dividends) still stand. Per `round2-withdrawn/round2-notes.md`, the owner has since chosen to require each
  draft's own t-hurdle in the final.

### Process record (1.5)

- **The 1.5 code came from the page's change list only.** It did not use `qlab/`, and no `research/reports/` file was
  opened before the save.
- **After the save:**
  - I compared my 1.4 block with `round2-withdrawn/`. It still matches exactly: every summary field to 1e-14, and
    the daily series to 4.9e-12.
  - I read `round2-withdrawn/README.md` and `round2-notes.md`.
  - I read the re-run's per-rule file `round2_runs/D08.json` as soon as it appeared, before `round2.json` existed.
  - To find the one-day difference, I read the docstrings of `fill()` and `bars_stop_early()` and the
    zero-volume step in `qlab/stocks/panel.py`.
  - The re-run's spread snapshot (`round2_runs/half_spread_bps_stocks.snapshot.json`) is the same file as my input copy
    (identical sha256).

## Under conventions 1.4 (first audit; the lab's files are now in `research/reports/league-4/round2-withdrawn/`)

### Verdict

**No mismatch.** All six requested numbers and the daily series reproduce the lab's D08 row to floating-point precision.
The rebuild used only the drafts, the conventions page and the raw files. I found no bug in the lab's D08 computation.

**One open issue is in the verdict, not the numbers (an ambiguity in the written rules).** D08's t is 1.67, below its
own hurdle of 2.0. The lab still labels D08 "passes" in round 2. See finding F1. Settling this is the lead's or the
owner's call, and it should be settled before the held-back final is opened for D08.

### Comparison with the first run (now `research/reports/league-4/round2-withdrawn/round2.json`, row D08, and `round2_daily.csv`, column D08)

| Quantity | Clean room | Lab | Difference | Tolerance | Result |
|---|---|---|---|---|---|
| Sessions | 505 | 505 | 0 | | same |
| Trades | 903 | 903 | 0 | 2% | pass |
| Mean net excess a year | 25.419996% | 25.419996% | 7e-16 | 10% rel. or 0.10 pt | pass |
| Mean gross excess a year | 26.438591% | 26.438591% | -8e-15 | (same) | pass |
| Cost a year | 1.018173% | 1.018173% | 2e-18 | | same |
| Volatility a year | 21.938% | 21.938% | 3e-16 | | same |
| Sharpe | 1.158707 | 1.158707 | 2e-15 | | same |
| Newey-West t (5 lags) | 1.667685 | 1.667685 | 3e-15 | 0.15 | pass |
| Daily net series | 505 days | 505 days | correlation 1.0; largest gap 4.9e-12 (2020-05-14) | | same |

The largest daily differences (4.9e-12 at most) are the CSV's 10-significant-digit rounding.

Other reported fields also match: by-year compounded returns (+16.90% in 2020, +35.63% in 2021); max drawdown 31.89%;
exposure 77.43%; win rate 58.14%; average win +5.026% and average loss -4.294%; expectancy +1.1245% a trade; 8.660 nights
and 120.88 segments held; 193 distinct keys; top-5 share of P&L 0.23792 (additive segment P&L); mean at double cost
24.401%; 10 positions dropped at the start. Beta to SPY is 0.77881 against the lab's 0.77880, and alpha 6.693% a year
(t 1.035) against 6.690% (t 1.034). The small gap comes from my SPY source, Yahoo's daily file; the lab uses its fund
panel. The twin's p (0.036) was not rebuilt because it was not asked for.

### My rebuilt baseline under 1.4 (saved before the comparison)

- Sessions 505 (253 in 2020, 252 in 2021). Trades 903 entered at closes from 2020-01-02 to 2021-12-30:
  - 763 sold because the next session was flagged, 126 by the ten-session cap, 14 still open on 2021-12-31;
  - one of these, RTN_20200405, was ended by the stopped-trading rule.
- Mean net excess 25.420% a year; gross 26.439%; cost 1.018%; volatility 21.94%; Sharpe 1.159; Newey-West t 1.668
  (gross t 1.735).
- Sessions with a position: 504 of 505 (99.8%; only 2020-01-02 is flat). Average 15.5 positions; 77.4% of nights held.
- Sessions held per trade: 8 (374 trades), 9 (245), 10 (235), fewer than 8 (49). The most common case is an actual
  ex-date one session before the predicted one.
- 85.6% of the trades that closed were sold at the last close before an actual ex-dividend date (83.4% of 2020's
  entries, 87.8% of 2021's). That is above the tombstone's two-thirds.
- In round 2 the 20 places bound on 66 sessions; 170 of 1,073 candidates were left out by the yield ranking.
- Variants (reported, not deciding):
  - one day segment instead of 13 compounded 30-minute bars: 25.18%, t 1.646;
  - costs doubled: 24.40%, t 1.601;
  - rule restarted with 20 free places on 2020-01-02: identical, because no early-January session had more candidates
    than places.

### Hand check of the first three trades (from the raw files, by separate code)

| | EOG | PNC | GD |
|---|---|---|---|
| Four latest dividends at entry (section 1a amounts) | 2019-01-16 0.2206, 04-15 0.2177, 07-16 0.2959, 10-16 0.2851 | 01-16 0.9524, 04-15 0.9457, 07-18 1.1508, 10-16 1.1446 | 01-17 0.9328, 04-11 1.0218, 07-03 1.0143, 10-10 1.0280 |
| D4, then 242 sessions on = entry | 2019-01-16, entry 2020-01-02 | 2019-01-16, entry 2020-01-02 | 2019-01-17, entry 2020-01-03 |
| Predicted ex-date D4 + 252; p - D1 | 2020-01-16; 63 | 2020-01-16; 63 | 2020-01-17; 68 |
| In the month's top 200; flag on d+1 | yes; 0 | yes; 0 | yes; 0 |
| P at 15:30; Y = 4 x D1 / P | 83.96; 1.358% | 160.03; 2.861% | 179.83; 2.287% |
| Places on the entry day | 2 candidates, 11 free (10 carried, JPM sold that close) | same | 3 candidates, 10 free |
| Actual next event; exit | dividend 2020-01-16; sold at the 2020-01-15 close, 9 sessions | same | dividend 2020-01-16 (one session early); 2020-01-15, 8 sessions |
| Close in, close out, gross | 84.14, 86.74, +3.090% | 160.37, 154.08, -3.922% | 180.18, 181.61, +0.794% |
| Cost a side (max(0.15, rest) + 0.35 bp) | 6.4795 bp | 3.0323 bp | 2.5779 bp |

All three agree with the engine-style trade table in the JSON.

The first day with positions, 2020-01-03, worked by hand:
- Night segment 0.05 x (0.017233 - rf) + 0.05 x (-0.012222 - rf) = 0.00024642, where rf for the night is 4.15e-5.
- Less the entry costs charged on that night, 0.00004756.
- Times the product of the 13 thirty-minute bar segments, 0.99978539.
- Result: -1.5794682e-05, the lab's value to the digit. Adding each position's own close-to-close return instead would
  give -2.674e-05; the gap is the conventions' constant-weight compounding of segments.

The first round-2 session where places bound, 2020-01-27, was also checked by hand: 2 free places and 4 candidates.
XOM (yield 5.366%) and COF (1.556%) were bought; DHI (1.154%) and AAPL (1.000%) were left out. The yields recomputed from
the raw files agree.

### Interpretation choices (all made before any lab output was read)

1. **Universe.** A key is in the universe on d when it is in d's month list and its spell covers d.
   - A spell runs from its first change row up to the first row without the ticker. The last member day is that row's
     date minus one calendar day, and the key suffix names it.
   - `components.csv` was cut at 2021-12-31. A suffix after 2021-12-31 therefore means the spell still running at the
     cut.
   - All 370 keys ranked from 2016-04 to 2021-12 match exactly one spell, and every month row's first session lies
     inside its spell.
   - The panel holds those 370 keys.
2. **Corporate actions**, as section 1a with the 1.2 clarification:
   - a split ratio is snapped to the nearest p/q only within the rounding noise (0.01/c_split on both days) or 0.1%;
   - spin-offs are found from c_all;
   - the section 1b overrides were applied to 11 key-dates up to 2021. The EQT row's key is not in the panel.
   - Odd ratios that Alpaca books for spin-offs or mergers not in the corrections table (for example APD, CAG, DHR,
     FTV, HON, HPE, MET, VFC) stay splits. They raise the flag either way.
3. **`known["exdate"]`** is 1 on a derived event day, 0 on any other day with a daily bar, and NaN on a session without
   one. This only touches RTN after 2020-04-02, and reading it as 0 gives the same result.
4. **P(d,k)** is the last close of the 15-minute bars starting 09:30 to 15:15 (09:30 to 12:15 on the 12 early-close
   days). The 15-minute files carry after-hours bars on early-close days (KO on 2020-11-27 runs to 15:45). Those bars
   are outside the session and were excluded, both here and in the bar fills.
5. **The rule** follows the draft as written:
   - D1 to D4 come from the panel's own dividends from 2016-01-04, whatever U is;
   - entry when d - D4 = 242 with D1 to D4 taken as of d, and 50 <= p - D1 <= 75;
   - a candidate needs U = 1, a finite P, the flag on d+1 exactly 0, and not held or sold at this close;
   - exits come first: the flag on d+1 equal to 1, or the tenth session after purchase;
   - places = 20 less the keys still held; ties are ranked by Y, then key name;
   - Y uses the splits after D1;
   - nothing is bought or sold on 2021-12-31.
6. **Starting flat.** The rule runs on the whole panel. The 10 positions bought in the history and open on 2020-01-02
   are dropped from the scored weights but keep their places in the rule. The other reading, a rule restarted with free
   places, gives identical numbers.
7. **Costs.** Both trades happen in the closing auction. Each is charged on the next night's segment, as section 6 says.
   - The rate is the `rest` half-spread of the trade's year from `half_spread_bps_stocks_round2.json`. If that year is
     missing, the nearest sampled year is used (the earlier on a tie).
   - With no value at all, the half-spread is half a cent over that day's official open. This applies to FE, MXIM_20210829,
     FTV and IFF: 4 trades, 8 sides.
   - The rate is then max(0.15 bp, half-spread) + 0.35 bp. The round-2 table agrees with
     `data/reference/sp500/half_spread_bps_stocks.json` for every value up to 2021.
8. **Returns.**
   - Nights use section 2's total return and pay rf on held nights. rf is the IRX close / 100, forward-filled and floored
     at 0, accrued as rf of the previous session x calendar days / 360.
   - Days are 13 (or 7) thirty-minute bar segments with section 4's fills, compounded with the night (section 6).
   - Positions are 1/20 each.
9. **Stopped trading.** RTN_20200405 (bought 2020-03-25) has no bars after 2020-04-02, when it was merged into RTX.
   - Its last close, 116.96, is at least half the close 20 sessions earlier (184.52), so it is not a failure.
   - It ends at the 2020-04-02 close, pays its exit cost there, and is cash afterwards.
   - The rule keeps its place until the cap on 2020-04-08.
10. **Statistics.**
    - Mean x 252.
    - Sample standard deviation (n - 1) x sqrt(252).
    - Newey-West with floor(4 (505/100)^(2/9)) = 5 lags, Bartlett weights and autocovariances over n.
    - Trades counted are those entered in round 2.

### Findings

- **F1. The t hurdle: an ambiguity in the written rules, with a gap in the report.**
  - D08's own Prediction reads "In round 2 (2020-2021), net of costs, the rule's mean daily excess return is positive
    with t ≥ 2.0, and it beats its stock-swap twin (p ≤ 0.05)". Its front matter has `t_hurdle: 2.0`, and the league
    README's table gives "t 2.0".
  - The measured t is 1.67, and 1.73 before costs, so costs are not the reason it falls short.
  - The lab's general gate G2 (`qlab/research/gates.py`) does test `t_hac >= t_hurdle`.
  - League 4 judges a round with `qlab/research/league4.py: failed_conditions()` instead, which checks only the
    look-ahead test, money after costs and twin p ≤ 0.05. This follows the owner-approved round-2 list in `APPROVED.md`
    (look-ahead, money after costs, twins p ≤ 0.05, at least 300 trades), which D08's own tombstone repeats.
  - `round2.md` prints no t column and labels D08 "passes".
  - So D08 holds up under the approved list but not under its own written prediction. The final's conditions in
    `APPROVED.md` leave t out as well.
  - Context only: D06 (t 1.21) and D09 (t 1.23) are in the same position.
- **F2. Context, not deciding: most of the return is market exposure.** Beta to SPY is 0.78 and the alpha is 6.7% a
  year with t 1.03. The twin p of 0.036 is the only evidence that the stocks chosen beat random ones.
- **F3. A data issue both builds share.** Three 2020-2021 dividends look like Alpaca artefacts: LMT 2021-03-09 at 5.0048,
  DVN 2020-08-13 at 0.2603, and STX 2021-05-11 at 1.3339.
  - Each is a clean, lasting step of 1.5% to 2.1% in c_div/c. Each sits between two regular quarterly dates (7, 20 and
    34 sessions from the nearest regular one), and none matches an ex-date I know of (my knowledge, UNVERIFIED against
    a dividend calendar).
  - Section 1b corrects splits and spin-offs only, never dividends, so both builds count them.
  - Removing all three gives 906 trades, a mean of 25.22% and t 1.653. The verdict does not change.
- **F4. A cosmetic labelling issue.** `round2.json`'s `avg_minutes_held` for D08 (120.88) is the segment count, put
  there for the shared markdown table (`league4.py`, `_row`). It is not minutes.
- **F5. The draft's estimate against the outcome (not a bug).** Costs came to 1.02% a year, not the draft's estimate of
  about 0.4%. The measured cost a side averages 2.28 bp (median 1.92 bp, the 0.35 bp included), against the draft's
  assumed 0.85 bp. Trades (903) fell inside the draft's estimate of 800 to 1,000.
- **F6. A documented convention.** Compounding constant weights over the night and 13 thirty-minute bars adds 0.24 points
  a year compared with a single day segment (25.42% against 25.18%; t 1.668 against 1.646). Section 4 declares the
  simplification ("the drift of a holding's true weight is ignored").

### Process record

- **Read before my numbers were saved:**
  - the D08 and D03 drafts;
  - `RECONCILIATION.md`. I read the whole file. Its D08 counts (903 trades bought in round 2, 10 carried, 14 open at
    the end) were seen before the build; my first run matched them, and nothing was tuned to them;
  - `CONVENTIONS-STOCKS.md` 1.4 and `CONVENTIONS.md`;
  - the input and data files.
- **Not opened before saving:** `qlab/`, `research/reports/`, `ENGINE-NOTES.md`, `SIGNAL-COUNTS.md`.
- **Opened after saving:** `qlab/stocks/metrics.py`, `StockResult` in `qlab/stocks/engine.py`,
  `start_flat` / `run_scored` / `failed_conditions` / `_row` in `qlab/research/league4.py`, a search for `t_hurdle` in
  `qlab/`, `round2.json`, `round2.md`, `round2_daily.csv`, `APPROVED.md` and the league README.
- **Lockbox.** Every loader cuts at 2021-12-31 right after reading. One slip happened: an early `cat` of
  `action_corrections.csv` printed its three post-2021 reference rows (BDX 2022, DD and DD_20170831 2025). These are
  corporate-action metadata, not prices or returns, and nothing after 2021 was computed.
- **Reproduce:**
  - `.venv/bin/python research/audits/league4_D08_round2_cleanroom.py` (about 25 s) rewrites the JSON; a fresh
    run reproduces the saved file byte for byte (same sha256);
  - `... --compare` prints the table above.
  - The `compare()` function was added to the .py after the save; the rebuild code is unchanged.
