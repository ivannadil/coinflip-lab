# Stack 2 (card H043): builder A's notes

PAPER research only. Written 2026-12-12 with the build of the data panel and the stack (build contract sections 1 and
2). On real data only positions and data checks were run: no return, cost, twin or gate of H043, its sleeves or its
neighbours was computed. No `.env` was read and no network was used.

## B001: the lead's resolution, as built (2026-12-12)

The card's R1 check (is each sector fund's stored volume on one share basis across every split?) failed at XLF
2016-09-19, and its 26-week test could not pass there whatever the data: XLF's real volume rose about 75% across those
windows. The lead decided before any H043 result, with no return, cost or gate computed, and is amending R1's text on
main. Built here:

- **The data fix: a dated correction in code.** `ls_data.xlf_2016_09_19` divides XLF's stored volume before 2016-09-19
  by 1.231.
  - Yahoo booked the XLRE distribution of that day as a 1.231 split and scaled XLF's earlier volumes by it.
  - Its docstring carries the evidence (below). The stored file is never changed; the build corrects its own copy.
  - It applies only when the frame's `split` column books 1.231 on that day, the booking that scaled the volume. The
    stored file does.
- **The check: `b001_volume_check`**, in place of the card's 26-week test.
  - It covers every split before 2022 of a fund whose volume a rule reads: the nine sector funds, for N2.
  - The splits of SPY, IEF, HYG, GLD, USO and UUP are listed as not read. A split from 2022 on is listed and not
    checked.
  - The yardstick is Alpaca's raw daily volume, the sum of the held one-minute bars (`qlab.data.minute.load`, through
    `ls_data.minute_daily_volume`).
  - The check uses the 20 sessions before the split and the 20 from it on. It passes if the median stored / raw ratio
    before and after agree within 15%: |ln(before / after)| <= ln 1.15.
  - If it fails, the earlier stored volume is divided by the recorded ratio and checked again. If it still fails,
    `VolumeScaleError` is raised and the build stops.
  - Both ratios are reported for every split checked, in `meta["b001"]`. The check now runs before the stock panel is
    built, so a failure stops the build at once.
- **On the stored data** (a data check, before 2022):

  | Split | Median stored / raw, 20 sessions before | From the split on | \|ln\| (limit 0.140) | Result |
  |---|---|---|---|---|
  | XLF 2016-09-19 (1.231), as stored | 1.220 | 0.993 | 0.206 | fails |
  | XLF 2016-09-19, with the dated correction | 0.991 | 0.993 | 0.002 | passes |
  | USO 2020-04-29 (0.125) | not read | | | listed |

  - The earlier evidence agrees: stored / raw was 1.34 over the 26 weeks before and 1.05 over the 26 weeks after.
    Those were sums, with the panel's 30-minute fund bars, which leave out the 16:00 closing print.
  - All 40 sessions have a full set of one-minute bars (391 each).
  - Without the dated correction, the check's own step 3 makes the same division and passes (tested).
  - UUP: the stored file has no split at all. The lead's message said UUP has splits too; none is in the file.
  - `build_ls_data("2021-12-31")` now builds and the check passes.
- **Positions: none changes** (an allowed positions-only check; the build with the fix against a copy with XLF's
  stored volume put back).
  - Every decision of the nine sleeves is identical: 71 monthly decision points each and 312 N2 weeks, from 2016 on.
  - So are the card's targets and held weights, and the held weights of neighbours 1 to 4.
  - XLF's volume shock changes in the 26 weeks whose 26-week reference straddles the event (2016-09-23 to
    2017-03-17).
    - In three of them it crosses N2's 1.25: 2016-10-07, 2016-10-14 and 2016-11-04. All are before N2's first live
      week (2017-01-06, the first with betas), so N2 is in T-bills there either way.
    - In N2's 11 live weeks among them (2017-01-06 to 2017-03-17) it moves from 0.81-1.18 to 0.83-1.24, under 1.25
      either way. N2 is in T-bills in each of those weeks with and without the fix.
- **For the lead: real splits.** The check takes Alpaca's raw count as being on one share basis across the event.
  - That holds when no share count changed, as at XLF 2016-09-19.
  - At a real split it does not. Alpaca's bars are fetched with `adjustment=raw`, so the raw count changes basis by
    the ratio, while the stored volume, adjusted for splits, keeps one basis. That is bank B001's original bug.
  - There, the check would fail, and its step 3 would then undo a right adjustment and pass.
  - No fund the check reads has a real split before 2022. The five 2-for-1 splits of 2025-12-05 (XLB, XLE, XLK, XLU,
    XLY) are after it, so a live build lists them under `from_2022` and does not check them.
  - If the check is ever extended past 2021, the raw count must first be put on the split-adjusted basis at real
    splits.
- **Live builds (contract addition A1).** A live fund frame without a `split` column gets neither the correction nor
  the check. N2's 26-week windows in live use never reach 2016, so this cannot matter for the bot.
- `volume_check=False` still builds anyway for diagnostics, with the corrections applied, and records
  `meta["volume_check"] = "skipped"`. Builder B's runner must never pass it.

## Files

- `qlab/stocks/ls_data.py` (new): `LSData`, `build_ls_data`, `b001_volume_check`, `xlf_2016_09_19`
  (`DATED_VOLUME_CORRECTIONS`), `minute_daily_volume`, `blank_session_after`, `month_ranks_table`, `VolumeScaleError`.
- `qlab/strategies/stack2.py` (new): `Decision`, `LSStockStack`, `NotLiveError`, `CARD_PARAMS`.
- `qlab/strategies/slate4.py`: one import line at its bottom (`from . import stack2`), beside Stack 1's, so
  `ls_stock_stack` is in `incubator.REGISTRY` in every import order. The allowed edit; a test imports in five orders.
- `tests/test_stack2_build.py` (new).
- `research/CONVENTIONS-STOCKS.md`: the allowed dated section "Long-short paper research (card H043)", appended at
  the end. It states R7 to R9 in plain words and says that sections 1 to 11 are unchanged. Nothing else in the file
  changed (82 lines added, none removed; the old text is an exact prefix of the new). The page stays version 1.7.

## The API as built

```python
@dataclass
class LSData:                                  # exactly the contract's fields, plus an optional last one
    sessions, keys, O, H, L, C, V, night, day, split, dividend, spin_value, has_bar, U, rank, sector, funds, rf,
    month_ranks
    meta: dict = field(default_factory=dict)   # optional; tests may leave it out
    D, K                                       # properties
    def copy(self) -> LSData
    def truncate(self, end_pos: int) -> LSData
    def validate(self) -> None
    def has_blank_last(self) -> bool

def build_ls_data(end: str = "2021-12-31", *, volume_check: bool = True, verbose: bool = False, source=None,
                  funds: dict | None = None) -> LSData
def blank_session_after(data, U=None, rank=None, sector=None, month_ranks=None) -> LSData
def b001_volume_check(frames, first, until, raw_volume=None) -> tuple[dict, dict]   # (report, corrected frames)
def xlf_2016_09_19(frame) -> pd.DataFrame | None   # the dated correction; None when the split is not booked
def minute_daily_volume(symbol, start, end) -> pd.Series   # the held one-minute bars added up by session

@dataclass
class Decision:                                # exactly the contract's
    sleeve: str; decide: int; trade: int; until: int
    choice: np.ndarray; long: np.ndarray; short: np.ndarray; cash: bool

class LSStockStack(Strategy):
    name = "ls_stock_stack"
    def __init__(self, **params)               # the card's params; neighbours override weighting, legs, sizing or
                                               # sleeves_used
    sleeve_ids -> list[str]                    # R6's order, after sleeves_used
    def decisions(self, data, start=None) -> dict[str, list[Decision]]    # held in [start or S*, D)
    def score_start(self, data) -> int                                    # index of S*
    def betas(self, data) -> dict[int, np.ndarray]                         # every month-end and week-end session
    def held_weights(self, data, decisions=None, start=None) -> tuple[np.ndarray, np.ndarray]   # (night, day)
    # extras
    def all_decisions(self, data) -> dict[str, list[Decision]]            # every decision point with trade < D
    def first_live(self, data) -> dict[str, int]
    def targets(self, data, decisions=None) -> tuple[np.ndarray, np.ndarray]   # contract addition A4
    def decision_weights(self, data, decisions=None) -> dict[str, list[np.ndarray]]   # R5 at gross 1
    def equal_risk_shares(self, data, decisions=None) -> dict[int, dict[str, float]]
    def rule201(self, data) -> np.ndarray      # D x K bool
    def stop_events(self, data) -> list[tuple[int, int]]   # (L, k)
    def universe_report(self, data, night, day, start=None) -> dict
    def gross_range(self, night, day, start) -> dict
    def shares(self) -> dict[str, float]; symbols -> list[str]   # the fund series read (data only)
```

- Decisions returned are fresh objects. Their arrays are read-only, so a caller cannot change the cache.
- `weights(panel)` raises: the class runs on LSData only.

## For builder B (engine, twins, runner, noise test)

- **Which decisions the spells cover.** `decisions(data)` returns exactly the decisions whose positions are held in
  the window: `trade < D` and `until > S*`.
  - The first per sleeve is the one in force at S*. For N2 that is the week decided on 2017-01-27.
  - N2's live weeks of 2017-01-06, -13 and -20 are left out. So is a decision whose trade falls after the data (the
    month-end of 2021-12-31).
  - `all_decisions` returns every decision point, cash before live.
- **R9 in the weights.** `held_weights` applies R9.
  - The only place where `night[t]` differs from `day[t-1]` is the night after a stopped stock's last close: there
    the weight is 0.
  - The engine must book that exit at that close, or at zero for a failure (the conventions' rule). It can see it as
    this one kind of change between a day and the next night.
  - On the stored data there are 17 such endings, all delisted stocks.
- **R9 looks ahead by design.** The stop is known only five sessions later, as in the long-only engine. So a scramble
  test on held weights (G0) will see R9 move weights before a corruption point when blanking creates five empty
  sessions.
  - The card's G0 checks targets ("each sleeve's target weights in force from the next open, and their netted sum").
  - Use `decisions` (choice, legs, cash), `decision_weights` and `targets`, which have no R9 and no execution
    constraint.
  - The builder's own scramble test checks those at six points, two ways: random factors and blanking. The card's
    third way, thinning, is not in it.
- **Speed.** `held_weights` for a twin's decisions on the real data takes 0.027 s median, 0.031 s max, over 50
  twin-like decision sets. That is about 18 minutes for 40,000 calls. The first call on a data object derives its
  cache in about 1 s.
- **The cache.** `LSData` objects carry a cache of derived series (about 50 MB on the real data), held without a
  reference cycle. Never change an LSData's arrays in place after a call; change a `copy()`.

## Readings of the card (the card wins; these are where it left room)

1. **B001's check, in the lead's form** (above):
   - The sessions are XNYS sessions: the 20 before the split, and the split day with the 19 after it.
   - Every session of both sides needs a positive stored volume and a positive raw count. Otherwise the split cannot
     be judged, and it fails. So does a split with fewer than 20 sessions from it up to the data's end.
   - A ratio exactly on the limit passes, within 1e-12 (reading 10 below).
   - The raw count is every held one-minute bar of the date, the 16:00 closing print included.
   - A dated correction comes first and takes the place of step 3 for its split. XLF's is the same division, so a
     split that fails after it is not divided a second time.
   - "Before 2022" is a split day before 2022-01-01. Only splits inside the data count (after the first session, up to
     the data's end).
2. **month_ranks.** The contract says "every month up to end's month + 1". The build keeps the next month only when
   the last session ends its month, as the contract's own reading rule says ("reads nothing after end, except month
   m+1's list when end is a month's last session"). No decision is affected either way.
3. **Weeks and month-ends come from the XNYS calendar, not from the data.**
   - So a truncated LSData that ends mid-week has no week-end at its end.
   - WE(w-1) is the latest week-end before d.
   - LSData.sessions must be consecutive XNYS sessions (checked).
4. **"Latest beta at or before the decision"** (contract; card twin item 5). This uses the betas at every decision
   session of the data (each month-end and week-end), forward-filled per key.
5. **N2's choice set and liveness.**
   - A key's sector's inputs (VS and RR) must be defined (R4: "every input the rule reads").
   - R4's N < 50 rule applies to N2 too.
   - "Live" means a choice set of 50; that week may still be in cash.
   - The 26 reference weeks must lie inside the data.
   - A week's mean volume is over sessions with a finite stored volume.
6. **SP06's first stage** uses R4's one order (PRET descending, key ascending; Choice 10): Win is the first q and Los
   the last q. Inside each stage the order is ID ascending, then key ascending.
7. **SP27** counts a day as having a daily bar when `has_bar` holds and the volume is finite. V° uses the split ratios
   of the sessions after it, up to d.
8. **SE05.** FS(m-11) must be inside the data; data starting mid-month makes the key undefined. D_pred is the latest
   ex-date among the four lag months.
9. **SP12 and N1 regressions** solve the normal equations.
   - A key whose normal matrix has a condition number of 1e12 or more is undefined.
   - On the stored data the largest is 2.3e5 (SP12) and 5.2e5 (N1), so this never binds.
10. **Floating point at the card's thresholds.** A value exactly on a threshold counts, within 1e-12:
    - the band (|T - H| >= 0.0002);
    - Rule 201 (<= -10%);
    - N2's pressure (VS >= 1.25);
    - the cap (gross > 1).
11. **Rule 201's "close before".** It is the last close before the session, put on that session's share basis
    through the corporate actions in between, as the panel's night and the engine's gap rule do.
    - (B) uses the night bridged across a day without a bar, and needs a bar on t.
    - (A) needs a bar on t-1 (card).
12. **R9.**
    - "A held key" means the netted held weight over day[L] is not zero. A stock not held at its last close is not
      ended; its targets stay.
    - "Until each sleeve's next decision" means until the sleeve's first decision decided at or after the close of L.
      The decision made after that same close counts.
    - Only stops whose five empty sessions are inside the data count, as in the long-only engine.
13. **A decision with one empty leg** holds nothing, since R5 cannot size it. This could only come from a twin with
    every spell of one side dropped.
14. **Neighbour 1** (equal_risk_trailing):
    - A session's paper return is (1 + night) x (1 + day) - 1, the conventions' session rule.
    - A session counts as held if either segment held positions.
    - The night return is bridged across days without a bar.
    - It is computed before costs, netting and R9.
    - Paper returns come from every decision of the sleeve, including N2's live weeks before S*.
    - A decision takes the shares of the latest month-end at or before it. So N2's weeks traded in month m+1 use month
      m+1's shares, and a week that straddles a month-end keeps its share.
15. **Params.**
    - These must equal the card's, or the class raises: universe, history_from, shares, beta, cap, the nine sleeves,
      and legs' size, ties and weights (given the split).
    - These may vary: `weighting`, `legs.split`, `legs.min_choice_set`, `sizing`, `sleeves_used`, `band` and
      `costs.sec_rule_201`.
    - `costs` (apart from `sec_rule_201`), `twins` and `stack_noise_test` are accepted as any mapping. They are for
      builder B's engine, twins and noise test; this class reads none of them.
    - `sleeves_used` is a parameter with the nine as its default, since neighbour 4 names it.
    - The `shares` param is checked to be the card's 1/9; the effective share is 1 / (sleeves used).
16. **`universe: top200` only.** The ranks 201 to 400 look needs N3's 401 rule (Choice 20), which is not built.

## Contract additions from the shadow bot's spec

- **A1: `build_ls_data(end, *, source=None, funds=None)`.**
  - `source` goes to `build_stock_panel(source=...)`, and month_ranks then come from `source.top200()` so they agree
    with the panel's universe.
  - `funds` replaces the stored fund files; every one of the 15 must be given.
  - With both None the call is exactly as before (tested).
  - A live fund frame without a `split` column gets neither B001's correction nor its check. In live use N2's
    26-week windows never reach 2016, so that cannot matter for the bot.
- **A2: a trailing blank session** (`blank_session_after(data)` builds one).
  - A decision made at the last real close gets `trade` = the blank session and `until` = D. Every earlier decision and
    every held weight up to the last close are unchanged (tested).
  - On the blank session no key has a bar, so `held_weights` carries the held weights there (R7 step 4). The intended
    positions are in `targets(data)[1][-1]`.
  - The blank session does not count as a session without a bar for R9, so a stock with four empty real sessions is
    not called stopped. A trailing blank session may leave its corporate actions NaN.
- **A4:** `targets(data, decisions=None) -> (night, day)`, signed, before the band, cap, Rule 201, days without a bar
  and R9.

## Tests

- `tests/test_stack2_build.py`: 82 tests on synthetic LSData (100 made-up keys, 2016-01-04 to 2018-03-29, the real
  XNYS calendar), about 20 s.
  - Every sleeve's decision at every decision point (choice set, legs, cash) equals a slow copy written from the
    card's words: dates, loops, dictionaries, `np.linalg.lstsq`. This holds at fifths and, for SP06, SP19 and N2, at
    terciles.
  - Held weights equal a naive session-by-session loop for:
    - the card;
    - two twin-like decision sets (random keys in the real pattern);
    - neighbours 1 to 4 (neighbour 1 with its shares recomputed slowly).
  - R7 and R9 are checked by hand on tiny data:
    - the band at exactly 0.0002 and at 0.00019;
    - the cap;
    - Rule 201 (A) and (B) at exactly 10%, across a gap with a split, with covering allowed and a blocked short placed
      at the first open without a restriction;
    - days without a bar;
    - a stop of a long and of a short, with a monthly and a weekly sleeve, one of them deciding at the close of the
      last bar.
  - A look-ahead scramble at six points.
  - The B001 check on made-up volumes:
    - one share basis;
    - an earlier volume scaled by the ratio, corrected by step 3;
    - medians of exactly the 20 sessions on each side;
    - the 15% limit, inclusive;
    - a step the correction does not explain;
    - sides that cannot be judged;
    - the dated correction, booked or not, never applied twice;
    - funds not read and splits from 2022, listed and never asked for a raw count.
  - The B001 check on the stored XLF and fund files (skipped where they are not held): fails as stored, passes with
    the dated correction, and step 3 alone gives the same volume.
  - The build's assembly (monkeypatched sources, failing before the panel is built), contract additions A1 and A2,
    registration in five import orders, the params the class refuses, and the conventions' dated section.
  - A speed bound on real-sized synthetic data.
- **Planted bugs:** 24, one at a time, each run against the file. 23 were caught; one only after a test was added
  (a sleeve deciding at the close of the stopped stock's last bar). The other one ("the night carries the same day")
  is equivalent: held weights change only at processed sessions, where the night is written explicitly, so the
  output is identical.
  - For B001's new check, 20 more, all caught. Among them: a mean for the median, shifted or longer windows, step 3
    multiplying, step 3 after a dated correction, a failed step 3 kept, missing sessions dropped, other limits, the
    build using uncorrected frames or stopping only after the panel.
- **A pre-existing failure, not from this build:**
  `tests/test_h042_review.py::test_no_other_card_or_listed_bot_trades_the_six_added_funds` fails.
  - That test (H042's) forbids any card but H042 to name USO or UUP, because the fund engine charges them 10 bp.
  - The H043 card names both as N1's regressors (data only; this stack never holds a fund).
  - It fails the same way on the base commit 72c2472, before this build. It is another builder's test, so it was not
    edited.
  - Needs the lead: let H043 through, or have the test look only at fund-engine cards.
- **The strategy, registry and tick tests** (the files that reach `incubator.REGISTRY`: slate 2 to 4, Stack 1, H042,
  the frozen-bots fingerprint, the tick, the pipeline and the registry check of the stock-gates spec, with this file):
  1,010 tests, 1,009 passed, the one failure above.
- **The full suite (3,757 tests): not completed.** Two attempts were stopped.
  - The first stopped when the disk filled (no space left). Several agents' suites ran at once and swap reached about
    8 GB, which uses the same disk.
  - The second stopped because the machine's load average was about 190 on 8 cores. It ran under a guard that would
    stop it below 700 MB of free disk.
  - Before the stops, the first 185 tests (backup to the D09 paper book) passed, with only the suite's own expected
    failures and skips.
  - Run the full suite on the merged branch when the machine is quiet.

## Real-data checks (positions and data only)

| Check | Result |
|---|---|
| `build_ls_data("2021-12-31")` | builds; B001 passes with the dated correction (above). 1,511 sessions x 370 keys, 15 funds; 9 s on a quiet machine, 19 s at a load average near 170 |
| Data facts | no bar day lacks an open or a close; panel conventions 1.6; month lists 2016-04 to 2022-01 |
| D* and S* | 2017-01-31 and 2017-02-01, as the card expects; 1,239 window sessions |
| First live decisions | every monthly sleeve 2017-01-31; N2 2017-01-06 |
| Decisions in the window | 59 a monthly sleeve (no cash month); N2 257 weeks |
| Smallest choice set | 197 (N2); monthly sleeves 198 to 200. N < 50 never binds |
| N2's active weeks | 70 of 257 (27%); first 2017-03-24; by year 10, 22, 6, 14, 18 |
| Netted gross (day segments) | 0.333 to 0.562, mean 0.420; long side 0.17 to 0.31, short side 0.16 to 0.27 |
| Netting raises a position outside the universe | 4 times in 8,157 rises (3 sessions, 4 keys); never a new position |
| Stopped trading in the window | 31 stop events; 17 of the keys were held, all delisted stocks |
| Rule 201 | 1,452 universe key-days restricted at an open |
| B001 at XLF 2016-09-19 | as stored 1.220 / 0.993 (fails); corrected 0.991 / 0.993 (passes). No position changes |

The rows above the last were measured on the diagnostic build before the fix. The fix changes no decision, target or
held weight, so they stand.
