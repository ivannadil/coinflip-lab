# Stack 2 (card H043): the build contract

PAPER research only. Written by the lead on 2026-12-12, after the card was committed (23ce770) and before any code
or data run. The card (`research/hypotheses/H043-long-short-stock-stack.md`) is the spec. This page fixes only the
shapes and names, so that two builders, a blind tester and the shadow bot's spec writer can work in parallel. Where
this page and the card differ, the card wins; report the difference.

## Hard limits for every builder

- New files only, except the few lines listed under "Allowed edits".
- Never edit:
  - `qlab/stocks/engine.py`, `panel.py`, `twins.py`, `costs.py`, `leak.py` and `rules.py`;
  - anything under `qlab/stockbot/`, `qlab/optionsbot/`, `qlab/live/` or `qlab/execution/`;
  - `config/*`;
  - any test that is not yours.
- D09, the options bot and the fund bots must run byte-for-byte as before.
- No network. Never read a `.env`. No data run on real prices for any result:
  - no return, cost, twin or gate of H043, its sleeves or neighbours on real data;
  - positions, choice sets, data checks and timing of the code on real data are allowed.
- Never commit `data/cache`, and remove the `data/cache` symlink before you finish.

## Allowed edits (small, additive, each with a test showing every other path unchanged)

- `qlab/research/runner.py`: `qlab research run` sends a card with `engine: stocks_ls` to `qlab/research/ls_runner.py`, as it already sends `engine: stocks` to the stock runner.
- `qlab/cli.py`: `qlab noise-test --ls-stacks [--n 200]`.
- `qlab/strategies/__init__.py` or an existing registry import: register `ls_stock_stack` in `incubator.REGISTRY` (H042 did it through an import at the end of `slate4.py`).
- `research/CONVENTIONS-STOCKS.md`: a dated section "Long-short paper research (card H043)" that states R7 to R9 of the card. Nothing else in the file changes.

## 1. Data: `qlab/stocks/ls_data.py` (builder A)

```python
@dataclass
class LSData:
    sessions: pd.DatetimeIndex     # D sessions, XNYS, from 2016-01-04 to `end`
    keys: list[str]                # K keys of qlab.data.stocks.spells() that are ever in the universe in the data
    O: np.ndarray                  # D x K official open (raw), NaN where no daily bar
    H: np.ndarray                  # D x K high (raw)
    L: np.ndarray                  # D x K low (raw)
    C: np.ndarray                  # D x K official close (raw)
    V: np.ndarray                  # D x K shares
    night: np.ndarray              # D x K total-return night segment into session t (as the stock panel), NaN if none
    day: np.ndarray                # D x K open-to-close return of session t, NaN if none
    split: np.ndarray              # D x K split ratio on its ex-date (new shares per old), 1.0 otherwise
    dividend: np.ndarray           # D x K cash per share on its ex-date, 0.0 otherwise
    spin_value: np.ndarray         # D x K spin-off value per share on its date, 0.0 otherwise
    has_bar: np.ndarray            # D x K bool: a daily bar exists (conventions 1.5 and 1.6 outage rules)
    U: np.ndarray                  # D x K bool universe (card R2)
    rank: np.ndarray               # D x K float: rank on the session's month list, NaN if not listed
    sector: np.ndarray             # D x K int: 0..8 for XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY; -1 none
    funds: dict[str, dict[str, np.ndarray]]   # symbol -> {"adj_close": D, "volume": D}; SPY, IEF, HYG, GLD, USO, UUP, XLB..XLY
    rf: np.ndarray                 # D: ^IRX / 100, forward-filled, floored at 0
    month_ranks: dict[str, dict[str, int]]    # "YYYY-MM" -> {key: rank} for every month of top200.csv up to `end`'s month + 1

def build_ls_data(end: str = "2021-12-31") -> LSData
```

- Built from `qlab.stocks.panel.build_stock_panel` (read-only use), the fund files `data/cache/daily/<SYMBOL>.csv.gz`
  and `data/reference/sp500/top200.csv`.
- It reads nothing dated after `end`, except month m+1's list when `end` is a month's last session. That list is
  known in advance (card R2).
- LSData is a plain dataclass. Tests build it directly from made-up arrays.
- A `copy()` method exists, and `truncate(end_pos)` keeps sessions up to and including index `end_pos`.

## 2. The stack: `qlab/strategies/stack2.py` (builder A)

```python
@dataclass
class Decision:
    sleeve: str                    # "SP06", ..., "N3"
    decide: int                    # session index of the close the decision is made after
    trade: int                     # session index of the opening auction where it takes effect
    until: int                     # session index of the next trade of the same sleeve (exclusive), or D
    choice: np.ndarray             # int key indices of the choice set, sorted ascending
    long: np.ndarray               # int key indices of the long leg, sorted
    short: np.ndarray              # int key indices of the short leg, sorted
    cash: bool                     # True when the sleeve is in T-bills for this holding period

class LSStockStack(Strategy):
    name = "ls_stock_stack"
    def __init__(self, **params)          # the card's params; neighbours override weighting, legs, sizing or sleeves_used
    @property
    def sleeve_ids(self) -> list[str]     # in the card's R6 order, after sleeves_used
    def decisions(self, data: LSData) -> dict[str, list[Decision]]
    def score_start(self, data: LSData) -> int          # index of S*
    def betas(self, data: LSData) -> dict[int, np.ndarray]   # decide index -> K betas by R5 (NaN where undefined)
    def held_weights(self, data: LSData, decisions: dict[str, list[Decision]] | None = None,
                     start: int | None = None) -> tuple[np.ndarray, np.ndarray]
```

- `held_weights` returns (night, day): D x K signed held weights, zero before `start` (default S*). It applies:
  - R5 sizing, recomputed from the given decisions' keys, with each key's latest beta at or before the decision;
  - R7 (shares, netting, band, cap, Rule 201, no daily bar);
  - R9 (stopped trading).
  - Passing other decisions (a twin's) recomputes everything from those keys.
- **Speed.** `held_weights` for a twin's decisions must take at most about 0.1 s on the real-sized data (about 1,510
  x 400), because the noise test runs it 40,000 times. Report the measured time.

## 3. Engine, twins, runner, noise test (builder B)

- `qlab/stocks/ls_engine.py`:
  - `run_ls(night_w, day_w, data, costs, start, end) -> LSResult`.
  - LSResult holds:
    - daily net excess return (pd.Series over sessions start..end), gross before costs;
    - trading cost, borrow fee and bill charge per day;
    - long, short and gross exposure;
    - turnover;
    - a trades table, where a trade is a run of one key's same-sign held weight (card R9).
  - Costs follow card R8. `LSCosts` holds the cut spread table (as `stock_runner.pre_lockbox_spreads`), the borrow fee
    (0.01) and the bill charge on shorts. `scaled(k)` multiplies trading and borrow by k (G4 uses 2), never the bill
    charge.
  - **Speed.** `run_ls` must take at most about 0.05 s.
- `qlab/stocks/ls_twins.py`:
  - `spells(decisions) -> list[Spell]`.
  - `twin_decisions(decisions, data, rng) -> dict[str, list[Decision]]`, exactly as the card's twin section: draw
    order, eligibility, fallback, dropped spells counted.
  - The same function makes chance stacks.
  - Seeds as the card: twin j `[43, 0, j]`; chance stack c `[43, 1, c]`; its twins `[43, 2, c, j]`.
- `qlab/research/ls_runner.py`:
  - `run_prelock(hyp_id, rerun=False)` for `engine: stocks_ls`.
  - Card checks as the other runners. Then `runner.check_v2_in_force()`, AND the L/S noise report
    `research/reports/noise_test_ls_stacks_v2.json` must exist, be official and say ok. Both are checked before
    anything is recorded.
  - Ledger trials: the baseline and the four neighbours.
  - Evidence:
    - metrics;
    - G0, a scramble test on the daily path through `LSStockStack`: corrupt every field after a decision point,
      including the fund columns and rf; leave U, rank, sector and month_ranks alone; the held weights up to that
      point must be unchanged;
    - twins (200);
    - G4 cost stress;
    - alpha against SPY, reported only;
    - the stock G5 halves;
    - post-publication;
    - neighbours;
    - DSR, family forecast_combination.
  - Gates: `gates.pre_lockbox_stocks(ev, hurdle, gates_version="v2")`.
  - Report: `research/reports/H043/prelock.json` and `.md`, plus the daily csv, as the stock runner writes them.
  - A ledger verdict row.
  - Each sleeve's stand-alone net result is reported, never deciding.
- `qlab/research/ls_noise.py` and `qlab noise-test --ls-stacks`:
  - 200 chance stacks x 200 twins, gates G1, G2, G3, G4 and G5 (v2).
  - It resumes where it stopped.
  - It writes `research/reports/noise_test_ls_stacks_v2.json` and `.md`, with `official` true only at n = 200.
  - A ledger verdict row NOISE-LS-STACKS-V2, never trials.
  - It must finish in about 2 hours on this Mac. Report the measured time per stack.

## 4. The shadow bot (later, its own spec: `research/drafts/stack-2/BOT-SPEC.md`)

- It calls `build`-like data on live feeds, `LSStockStack.decisions` and `held_weights` with the card's frozen
  params, and `ls_twins.twin_decisions` with seed `[43, 3]` for the control book.
- Nothing in the research build may assume it runs only on 2016-2021 data.
