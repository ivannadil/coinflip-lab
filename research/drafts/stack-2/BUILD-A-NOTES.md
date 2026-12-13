# Stack 2 (card H043): builder A's notes

PAPER research only. Written 2026-12-12 with the build of the data panel and the stack (build contract sections 1 and
2). On real data only positions and data checks were run: no return, cost, twin or gate of H043, its sleeves or its
neighbours was computed. No `.env` was read and no network was used.

## Needs the lead: the B001 volume check fails, so the build stops

The card (R1) says the build checks that each sector fund's stored volume is on one share basis across every split,
and stops and reports a data fix if not. Before 2022 the only split is XLF on 2016-09-19 (ratio 1.231).

- **The card's test fails.** The mean stored volume over the 26 calendar weeks from the split, divided by the mean
  over the 26 weeks before it, is 1.369. That is nearer the ratio than 1 (the rule of `stack1.xa09_scale_check`:
  |ln jump| above |ln ratio| / 2 = 0.104 fails).
- **But that test is confounded here.** XLF's raw share volume (Alpaca's counts, below) was about 75% higher in the
  after-window than before it; that window holds the months after the November 2016 election. So even correctly based
  volume jumps by more than the ratio there (about 1.69 after the fix below), and this test cannot pass at XLF
  2016-09-19, whatever the data.
- **A cleaner yardstick says the stored volume really is off.** Compared with Alpaca's raw one-minute volume for the
  same days (the panel's fund bars, read-only):
  - stored / raw is 1.340 over the 26 weeks before and 1.051 after, a step of 0.784 (the panel's bars leave out the
    16:00 closing print);
  - straight from the one-minute files (closing print included), the median ratio is 1.21 in the 40 sessions before
    and 1.00 after.
- **Reading:** Yahoo multiplied XLF's volume before 2016-09-19 by its 1.231 "split" ratio. The event was, to my
  knowledge, the special distribution of XLRE shares to XLF holders, not a share split (UNVERIFIED: no document was
  opened here). The data agree as far as they can: the step is in stored / raw volume, so it is the stored series
  that changes basis at the event. The stored volume before the
  event is too large by a step of 1.21 to 1.28 (the two measures above), consistent with the 1.231 ratio.
- **Effect on positions (allowed check):** none. With the candidate fix (the stored XLF volume before 2016-09-19
  divided by 1.231), no N2 decision changes, from 2016 on. XLF's volume shock in the window's first weeks moves only
  from 0.81-1.04 to 0.83-1.07, far below 1.25.
- **What the code does:**
  - `build_ls_data()` raises `VolumeScaleError` with the numbers.
  - `build_ls_data(..., volume_check=False)` builds anyway for diagnostics and records `meta["volume_check"] =
    "skipped"`. Builder B's runner must never pass it.
- **Two decisions for the lead:**
  1. The data fix. Proposed: divide the stored XLF volume before 2016-09-19 by 1.231, in a small committed
     corrections file that the build reads. No such file and no fix were made here.
  2. The check's form. The card's test cannot pass at this split even after the fix. Proposed: the same 26-week
     comparison on stored / raw volume (the diagnostic above, now in the report as `raw_count`), expecting no step for
     a distribution. A true split (for the lockbox: 2025-12-05) changes the raw share count, so there the step is
     expected to be about the ratio. Not decided here.

## Files

- `qlab/stocks/ls_data.py` (new): `LSData`, `build_ls_data`, `b001_volume_check`, `blank_session_after`,
  `month_ranks_table`, `VolumeScaleError`.
- `qlab/strategies/stack2.py` (new): `Decision`, `LSStockStack`, `NotLiveError`, `CARD_PARAMS`.
- `qlab/strategies/slate4.py`: one import line at its bottom (`from . import stack2`), beside Stack 1's, so
  `ls_stock_stack` is in `incubator.REGISTRY` in every import order. The allowed edit; a test imports in five orders.
- `tests/test_stack2_build.py` (new).
- Not done: the dated section of `research/CONVENTIONS-STOCKS.md` (an allowed edit, but not in builder A's brief).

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
def b001_volume_check(frames, first, until, raw_volume=None, weeks=26) -> dict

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

1. **B001's test form** (above):
   - xa09's rule: a jump nearer the ratio than 1 on the log scale fails.
   - The windows are the 26 calendar weeks before the split's week, and the 26 weeks from the split day.
   - A side with fewer than 20 sessions fails (fail closed).
   - The raw-count comparison is reported, never deciding.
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
  - A live fund frame without a `split` column passes B001 trivially. The bot spec should say how live volumes are
    based.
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

- `tests/test_stack2_build.py`: 75 tests on synthetic LSData (100 made-up keys, 2016-01-04 to 2018-03-29, the real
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
  - The B001 check, the build's assembly (monkeypatched sources), contract additions A1 and A2, registration in five
    import orders, and the params the class refuses.
  - A speed bound on real-sized synthetic data.
- **Planted bugs:** 24, one at a time, each run against the file. 23 were caught; one only after a test was added
  (a sleeve deciding at the close of the stopped stock's last bar). The other one ("the night carries the same day")
  is equivalent: held weights change only at processed sessions, where the night is written explicitly, so the
  output is identical.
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
| `build_ls_data("2021-12-31")` | stops: `VolumeScaleError` (B001, above) |
| Diagnostic build (`volume_check=False`) | 1,511 sessions x 370 keys, 15 funds, about 9 s |
| Diagnostic build, data facts | no bar day lacks an open or a close; panel conventions 1.6; month lists 2016-04 to 2022-01 |
| D* and S* | 2017-01-31 and 2017-02-01, as the card expects; 1,239 window sessions |
| First live decisions | every monthly sleeve 2017-01-31; N2 2017-01-06 |
| Decisions in the window | 59 a monthly sleeve (no cash month); N2 257 weeks |
| Smallest choice set | 197 (N2); monthly sleeves 198 to 200. N < 50 never binds |
| N2's active weeks | 70 of 257 (27%); first 2017-03-24; by year 10, 22, 6, 14, 18 |
| Netted gross (day segments) | 0.333 to 0.562, mean 0.420; long side 0.17 to 0.31, short side 0.16 to 0.27 |
| Netting raises a position outside the universe | 4 times in 8,157 rises (3 sessions, 4 keys); never a new position |
| Stopped trading in the window | 31 stop events; 17 of the keys were held, all delisted stocks |
| Rule 201 | 1,452 universe key-days restricted at an open |
| B001 at XLF 2016-09-19 | fails, as above; the candidate fix changes no position |
