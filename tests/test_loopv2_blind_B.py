"""Blind tests of loop v2, part B: the power check (research/drafts/loop-v2/BUILD-SPEC.md, part B). PAPER research only.

Written from BUILD-SPEC.md, PLAN.md, the constitution, research/memory/build-lessons.md and the lab's code as it stood
before the build (the ledger, cards, runner, engine, stats, gates, the strategies), without seeing
qlab/research/power.py.
The module is imported at the top on purpose: before the build this file cannot even be collected, and after the merge
a missing module fails loudly.

Nothing here reads a real price, a real ledger or any file under var/. Every market is made up (qlab.data.store.load is
replaced by a function that fails, and the panel builders hand out made-up panels), every ledger is a temporary file,
and a fence refuses (and records) any write under the lab's folders, any open of a database under their var/ folders
and any network call. A card file from research/hypotheses (H044, H037, H043) is only ever read.

Covered:
  1. refusals: ValueError with a plain message for a missing edge, a card that cannot be read and an unknown engine,
     before any panel is built;
  2. the result: every field the spec names, the threshold from budget.POWER_MIN, the verdict rule, shares of the
     simulations, p_all no larger than any one gate's share, the window cut at config.VALIDATION_END, determinism;
  3. the ledger: n_family = the family's non-lockbox trials + 1 + the neighbours; the family's Sharpe values set G9's
     bar; read-only (mode=ro, unchanged bytes, no journal), config.DB_PATH read at call time, a missing ledger refused
     and never created; no ledger or report writer is imported or called;
  4. the method on made-up data: whole sessions resampled in blocks with a mean of 10 (both segments and every symbol
     together), the calendar, VIX and rates kept real, prices on the real scale, the planted edge's size;
  5. the guard: the engine never runs on the real window, and a strong real edge is invisible to the check;
  6. calibration: the closed-form case at three edge sizes, zero edge and a large edge on H044's card, G1 deciding;
  7. stock and long-short cards: the analytic G9 answer, nothing simulated, no panel and no engine;
  8. the command: --refuse appends one entry with the named fields when the verdict is not_judgeable, append-only,
     writes nothing (and says so) when judgeable, nothing without --refuse, nothing in the ledger; the register file.

Readings where the spec is open (the stricter one is taken each time):
  R1. check()'s CARD is a path to the card file; the check reads it itself (so "the card cannot be read" is its own
      ValueError, a missing file included).
  R2. Refusals come before any work: no panel is built for a card the check refuses.
  R3. `--edge PCT` is in percent (--edge 0.5 is 0.5% a year), and the register's edge_annual is the fraction, as in
      check()'s result.
  R4. A ledger path that does not exist is refused (any exception) and is not created: counting no trials would
      understate G9's bar and let a card through.
  R5. "Inputs that are not prices of the traded symbols stay real" is read as: the synthetic panels keep the real
      sessions and the real VIX and rate series exactly.
  R6. "Starting at the real first prices" is read loosely: the synthetic first prices are on the real scale (within
      10%), so any anchoring at the window's first prices passes.
  R7. Long-short cards (engine: stocks_ls, card H043) take the analytic path, as stock cards do (the heading names
      "Stock and long-short cards"), with the card's own scored_pre_lockbox window.
  R8. The analytic G9 bar uses n = the family's trials + 1 + the card's neighbours (as B1's n_family; with four
      neighbours this equals A2's "its own five trials added"), sessions = the card's scored_pre_lockbox sessions on
      the exchange calendar, years = sessions / 252, and the sample variance (ddof 1) of the family's sr_daily values.
      For a stock card the Sharpe ratio is passed as edge_annual and also written in the card's power block as
      sharpe_annual, so either source gives the same number.
  R9. The engine guard refuses ANY backtest on a panel whose returns equal the real window's (the spec's wording),
      not only the card's own positions.
  R10. The register tests run the command at its default number of simulations: a build that keeps small smoke runs
      out of the register (build lesson 7) and a build that does not both pass.
  R11. "one plain sentence": a non-empty string on one line.

Speed: the made-up panels are small (one to five funds, three to twelve years). The calibration test uses 160
simulations at each of three edges on one fund over five years; the register tests use the default 200 on one fund;
every other test uses 3 to 30 simulations. The whole file is meant to run in well under two minutes.
"""
from __future__ import annotations

import argparse
import ast
import builtins
import hashlib
import io
import json
import math
import os
import re
import socket
import sqlite3
import zlib
from datetime import date
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import pytest
import yaml

import qlab.research.memory  # noqa: F401  (imported before any test points the lab's home elsewhere)
import qlab.stocks.panel as stock_panel
from qlab import cal, config
from qlab.backtest import engine, stats
from qlab.data import panel as panel_mod
from qlab.data import store
from qlab.research import budget, cards, gates, ledger, runner, stock_runner
from qlab.research import power  # the module under test: imported normally, so a missing module fails loudly
from qlab.strategies import incubator
from tests.synth import panel_from_prices

ORIGINAL_BUILD_PANEL = panel_mod.build_panel
ORIGINAL_RUN_BACKTEST = engine.run_backtest
ORIGINAL_REGISTER = Path(budget.NOT_JUDGEABLE_FILE)
REPO = Path(__file__).resolve().parents[1]
REAL_ROOT = Path(config.ROOT).resolve()
LIVE_ROOT = Path(os.path.expanduser(stock_runner.LAB_FOLDER)).resolve()     # ~/coinflip-lab, where the bots run
CARDS = REPO / "research" / "hypotheses"
H044_CARD = CARDS / "H044-halloween-five-equity-funds.md"
H037_CARD = CARDS / "H037-earnings-announcement-premium.md"
H043_CARD = CARDS / "H043-long-short-stock-stack.md"
REGISTER = REPO / "research" / "memory" / "not-judgeable.yaml"

RESULT_KEYS = ("p_g2", "p_g3", "p_g9", "p_all", "g1_ok", "sims", "seed", "edge_annual", "family", "n_family",
               "window", "gates_version", "method", "threshold", "verdict")
REGISTER_FIELDS = ("date", "card", "title", "family", "edge_annual", "p_all", "p_g2", "p_g3", "p_g9", "reason",
                   "code_sha")
H044_FUNDS = ["SPY", "DIA", "QQQ", "IWM", "EFA"]
FAMILY = "calendar_behavioural"            # H044's family: one of the lab's 18 (a made-up card here uses it too)
VERDICTS = ("judgeable", "not_judgeable")
WRITERS = {"ledger": ("connect", "upsert_hypothesis", "set_status", "record_trial", "record_lockbox", "record_verdict",
                      "add_paper"),
           "runner": ("_write_report", "rerender", "run_prelock", "run_fdr", "run_lockbox", "refresh_derived",
                      "noise_test"),
           "stock_runner": ("write_daily", "write_spreads_snapshot", "run_prelock")}


# ====================================================================================================== the fence
class Fence:
    """Refuses, for one test, every write under the lab's folders (the one qlab is imported from and ~/coinflip-lab,
    the live folder), every open of a database under their var/ folders and every network call. Each refusal is
    recorded as well as raised, so code that swallows the error still fails the test."""

    def __init__(self, allowed: Path):
        self.allowed = Path(allowed).resolve()
        self.roots = {REAL_ROOT, LIVE_ROOT}
        self.vars = {REAL_ROOT / "var", LIVE_ROOT / "var"}
        self.seen: list[str] = []

    @staticmethod
    def path(target) -> Path | None:
        if isinstance(target, int):
            return None
        try:
            text = os.fsdecode(target)
        except TypeError:
            return None
        if text.startswith("file:"):
            text = text[5:].split("?", 1)[0]
        if not text or text == ":memory:":
            return None
        p = Path(text).expanduser()
        if not p.is_absolute():
            p = Path.cwd() / p
        try:
            return p.resolve()
        except OSError:
            return p

    @staticmethod
    def under(p: Path, root: Path) -> bool:
        return p == root or root in p.parents

    def protected(self, target) -> bool:
        p = self.path(target)
        if p is None or self.under(p, self.allowed):
            return False
        return any(self.under(p, r) for r in self.roots)

    def in_var(self, target) -> bool:
        p = self.path(target)
        return p is not None and not self.under(p, self.allowed) and any(self.under(p, v) for v in self.vars)

    def refuse(self, what: str, target) -> None:
        self.seen.append(f"{what}: {target}")
        raise PermissionError(f"blind-test fence: {what} {target}")


@pytest.fixture(autouse=True)
def fence(tmp_path, monkeypatch):
    f = Fence(tmp_path)
    real_open, real_os_open, real_mkdir, real_connect = builtins.open, os.open, os.mkdir, sqlite3.connect

    def guarded_open(file, mode="r", *a, **k):
        if isinstance(file, (str, bytes, os.PathLike)) and set(str(mode)) & set("wax+") and f.protected(file):
            f.refuse("open for writing", file)
        return real_open(file, mode, *a, **k)

    def guarded_os_open(path, flags, *a, **k):
        if k.get("dir_fd") is None and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC) \
                and f.protected(path):
            f.refuse("os.open for writing", path)
        return real_os_open(path, flags, *a, **k)

    def guarded_mkdir(path, *a, **k):
        if k.get("dir_fd") is None and f.protected(path) and not os.path.exists(path):
            f.refuse("mkdir", path)
        return real_mkdir(path, *a, **k)

    def one(name, real):
        def guarded(path, *a, **k):
            if k.get("dir_fd") is None and f.protected(path):
                f.refuse(name, path)
            return real(path, *a, **k)
        return guarded

    def two(name, real):
        def guarded(src, dst, *a, **k):
            if k.get("src_dir_fd") is None and k.get("dst_dir_fd") is None and (f.protected(src) or f.protected(dst)):
                f.refuse(name, f"{src} -> {dst}")
            return real(src, dst, *a, **k)
        return guarded

    def guarded_connect(database, *a, **k):
        text = os.fsdecode(database) if isinstance(database, (str, bytes, os.PathLike)) else ""
        if f.in_var(text):
            f.refuse("a database under var/", text)
        if f.protected(text) and "mode=ro" not in text:
            f.refuse("a database opened for writing", text)
        return real_connect(database, *a, **k)

    def no_network(*a, **k):
        f.seen.append("a network call")
        raise OSError("blind-test fence: no network in these tests")

    monkeypatch.setattr(builtins, "open", guarded_open)
    monkeypatch.setattr(io, "open", guarded_open)
    monkeypatch.setattr(os, "open", guarded_os_open)
    monkeypatch.setattr(os, "mkdir", guarded_mkdir)
    for name in ("remove", "unlink", "rmdir"):
        monkeypatch.setattr(os, name, one(name, getattr(os, name)))
    for name in ("rename", "replace"):
        monkeypatch.setattr(os, name, two(name, getattr(os, name)))
    monkeypatch.setattr(sqlite3, "connect", guarded_connect)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket.socket, "connect_ex", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    yield f
    assert not f.seen, "touched what these tests must never touch: " + "; ".join(f.seen[:6])


# ====================================================================================================== made-up markets
class World:
    """A made-up market on the real exchange calendar. Each symbol has night and day returns (normal, zero mean over
    the pre-lockbox part: no drift hides in the window), prices rebuilt from 100. It runs past config.VALIDATION_END on
    purpose, so a check that read lockbox sessions would show it. VIX and the T-bill rate vary from session to session,
    so a check that replaced them would show that too."""

    def __init__(self, start="2010-01-04", end="2022-06-30", seed=0, night_sd=0.006, day_sd=0.010, rf=0.0,
                 vary_aux=False):
        self.sessions = cal.sessions(start, end)
        self.seed, self.night_sd, self.day_sd = seed, night_sd, day_sd
        n = len(self.sessions)
        self.pre = np.asarray(self.sessions <= pd.Timestamp(config.VALIDATION_END))
        i = np.arange(n)
        self.vix = 15.0 + 10.0 * np.abs(np.sin(i / 50.0)) if vary_aux else np.full(n, 20.0)
        self.rf = 0.01 + 0.005 * np.sin(i / 300.0) if vary_aux else np.full(n, float(rf))
        self.returns: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    def generate(self, symbol: str, night_sd=None, day_sd=None) -> tuple[np.ndarray, np.ndarray]:
        rng = np.random.default_rng([self.seed, zlib.crc32(symbol.encode())])
        n = len(self.sessions)
        rn = rng.normal(0.0, self.night_sd if night_sd is None else night_sd, n)
        rd = rng.normal(0.0, self.day_sd if day_sd is None else day_sd, n)
        return self.set(symbol, rn, rd)

    def set(self, symbol: str, rn, rd) -> tuple[np.ndarray, np.ndarray]:
        rn, rd = np.array(rn, dtype=float), np.array(rd, dtype=float)
        pre = self.pre
        rn[0] = 0.0
        rn[1:][pre[1:]] -= rn[1:][pre[1:]].mean()        # zero mean over the window's nights (the first has none)
        rd[pre] -= rd[pre].mean()                         # and over its days
        rn[0] = 0.0
        self.returns[symbol] = (rn, rd)
        return rn, rd

    def prices(self, symbol: str) -> tuple[np.ndarray, np.ndarray]:
        if symbol not in self.returns:
            self.generate(symbol)
        rn, rd = self.returns[symbol]
        closes = 100.0 * np.cumprod((1.0 + rn) * (1.0 + rd))
        prev = np.r_[100.0, closes[:-1]]
        return prev * (1.0 + rn), closes

    def panel(self, symbols) -> panel_mod.Panel:
        opens, closes = {}, {}
        for s in symbols:
            opens[s], closes[s] = self.prices(s)
        p = panel_from_prices(self.sessions, opens, closes, vix=self.vix)
        p.aux["RF"] = pd.Series(self.rf, index=self.sessions, dtype=float)
        p.fields["dividend"] = pd.DataFrame(np.nan, index=self.sessions, columns=list(symbols))
        return p

    def window(self, symbols) -> panel_mod.Panel:
        """What runner.scored_panel gives for these symbols: the panel cut at config.VALIDATION_END."""
        return self.panel(symbols).truncate(config.VALIDATION_END)


def install(monkeypatch, world: World) -> None:
    """The made-up market replaces the lab's: every panel builder hands out the world's panels, and reading a real
    price file fails."""
    def fake_build_panel(symbols, start=None, end=None):
        p = world.panel(list(symbols))
        if start is not None or end is not None:
            p = p.window(start or p.sessions[0], end or p.sessions[-1])
        return p

    def no_real_prices(*a, **k):
        raise AssertionError("a real price file was read; these tests give the check made-up markets only")

    monkeypatch.setattr(runner, "build_panel", fake_build_panel)
    monkeypatch.setattr(panel_mod, "build_panel", fake_build_panel)
    patch_aliases(monkeypatch, ORIGINAL_BUILD_PANEL, fake_build_panel)
    monkeypatch.setattr(store, "load", no_real_prices)


def patch_aliases(monkeypatch, original, replacement) -> None:
    """Whatever name power.py gave a lab function when importing it, the replacement is used there too."""
    for name, value in list(vars(power).items()):
        if value is original:
            monkeypatch.setattr(power, name, replacement)


def same_returns(p: panel_mod.Panel, real: panel_mod.Panel) -> bool:
    """True when the panel's night and day returns are the real window's (on at least 90% of its sessions)."""
    cols = [c for c in p.fields["c"].columns if c in real.fields["c"].columns]
    common = p.sessions.intersection(real.sessions)
    if not cols or len(common) < 30 or len(common) < 0.9 * len(p.sessions):
        return False
    pairs = ((p.r_day(), real.r_day()), (p.r_night(), real.r_night()))
    return all(np.allclose(a[cols].loc[common].to_numpy(float), b[cols].loc[common].to_numpy(float), atol=1e-12,
                           equal_nan=True) for a, b in pairs)


class EngineSpy:
    """Wraps the lab's engine: a backtest on a panel whose returns equal the real window's raises (and is recorded);
    every other panel is kept for the test to look at."""

    def __init__(self, real: panel_mod.Panel, keep: bool = True):
        self.real, self.keep = real, keep
        self.panels: list = []
        self.calls = 0
        self.on_real = 0

    def wrap(self, orig):
        def run_backtest(w_night, w_day, panel, costs=None):
            if same_returns(panel, self.real):
                self.on_real += 1
                raise AssertionError("the engine was asked to run on the real window's returns")
            self.calls += 1
            if self.keep:
                self.panels.append((panel, w_night, w_day))
            return orig(w_night, w_day, panel, costs)
        return run_backtest


def spy_engine(monkeypatch, real: panel_mod.Panel, keep: bool = True) -> EngineSpy:
    spy = EngineSpy(real, keep)
    wrapped = spy.wrap(ORIGINAL_RUN_BACKTEST)
    monkeypatch.setattr(engine, "run_backtest", wrapped)
    monkeypatch.setattr(runner, "run_backtest", wrapped)
    patch_aliases(monkeypatch, ORIGINAL_RUN_BACKTEST, wrapped)
    return spy


# ================================================================================================== cards and ledgers
POWER_BLOCK = {"checked_on": "2026-12-16", "sims": 200, "p_all": 0.6, "verdict": "judgeable",
               "source": "a made-up literature note for a blind test (no real source)"}


def write_card(path: Path, **over) -> Path:
    """A made-up draft card that meets every card rule (a family from the lab's list and a complete power: block, so
    part C's checks pass too). PAPER research only; no real source."""
    meta = {"id": "H901", "title": "Made-up card for a blind test of the power check", "family": FAMILY,
            "status": "CARD", "novelty": "replication", "engine": "daily", "strategy": "halloween_funds",
            "params": {"funds": ["AAA"], "first_month": 11, "last_month": 4}, "null": "shift", "t_hurdle": 2.0,
            "benchmarks": ["AAA"], "neighbors": [], "power": {**POWER_BLOCK, "edge_annual": 0.05}}
    for k, v in over.items():
        if v is None:
            meta.pop(k, None)
        else:
            meta[k] = v
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n\nMade-up card for a test. PAPER research "
                    "only: no rule here was or will be run on real data.\n")
    return path


def copy_card(source: Path, path: Path, **over) -> Path:
    """A real card's header (read only), with some fields replaced, as a made-up draft card."""
    _, head, _ = source.read_text().split("---", 2)
    meta = yaml.safe_load(head)
    meta.update(over)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\n" + yaml.safe_dump(meta, sort_keys=False) + "---\n\nA copy of a real card's header for a "
                    "blind test. PAPER research only.\n")
    return path


def card_meta(path: Path) -> dict:
    _, head, _ = Path(path).read_text().split("---", 2)
    return yaml.safe_load(head)


def make_ledger(path: Path, trials=()) -> Path:
    """A temporary research ledger with the lab's schema. trials: (hyp_id, family, kind, sr_daily). With no trials it
    still holds one counted trial of a family no test uses: the check refuses a ledger that holds no trial at all, as a
    worktree's or a fresh copy's would (BUILD-SPEC.md, Answers 13), and the spec gives check() "a temporary ledger with
    a few family trials"."""
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path)
    con.executescript(ledger.SCHEMA)
    for hyp, fam, kind, sr in (trials or [("H899", "a_family_no_test_uses", "baseline", 0.0)]):
        con.execute("INSERT INTO trials(hyp_id,family,kind,label,strategy,params,data_until,data_fingerprint,code_sha,"
                    "card_sha,started_at,metrics) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (hyp, fam, kind, kind, "made_up", "{}", "2021-12-31", "fp", "code", "card",
                     "2026-12-01T00:00:00+00:00", json.dumps({"sr_daily": sr, "t_hac": 1.0, "sharpe": 0.3})))
    con.commit()
    con.close()
    return path


def usual_trials(family=FAMILY):
    """Six counted trials in the family with a chance-sized spread of Sharpe values, two lockbox rows (not counted)
    and three trials of another family (not counted)."""
    srs = [0.010, 0.020, -0.010, 0.015, 0.000, 0.005]
    rows = [(f"H80{i}", family, kind, sr) for i, (kind, sr) in
            enumerate(zip(("baseline", "neighbour", "neighbour", "smoke", "rerun", "baseline"), srs))]
    rows += [("H800", family, "lockbox", 0.9), ("H805", family, "lockbox", -0.9)]
    rows += [("H810", "trend_following", "baseline", 0.3), ("H811", "trend_following", "neighbour", -0.3),
             ("H812", "trend_following", "baseline", 0.2)]
    return rows


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def as_days(window) -> list[str]:
    if isinstance(window, dict):
        window = [window.get("first"), window.get("last")]
    return [str(pd.Timestamp(str(x)).date()) for x in list(window)]


def is_share(v, sims: int) -> bool:
    return v is not None and 0.0 <= float(v) <= 1.0 and abs(float(v) * sims - round(float(v) * sims)) < 1e-6


def check_result_shape(res: dict, sims: int, simulated: bool = True) -> None:
    missing = [k for k in RESULT_KEYS if k not in res]
    assert not missing, f"check() leaves out {missing}"
    assert res["threshold"] == budget.POWER_MIN
    assert res["verdict"] in VERDICTS
    assert isinstance(res["method"], str) and res["method"].strip() and "\n" not in res["method"].strip()
    if simulated:
        for k in ("p_g2", "p_g3", "p_g9", "p_all"):
            assert is_share(res[k], sims), f"{k} = {res[k]!r} is not a share of {sims} simulations"
        assert res["p_all"] <= min(res["p_g2"], res["p_g3"], res["p_g9"]) + 1e-12
        assert isinstance(res["g1_ok"], (bool, np.bool_))
        want = "judgeable" if res["p_all"] >= budget.POWER_MIN and bool(res["g1_ok"]) else "not_judgeable"
        assert res["verdict"] == want, f"verdict {res['verdict']} with p_all {res['p_all']} and g1_ok {res['g1_ok']}"
    if res["p_all"] is not None and res["p_all"] < budget.POWER_MIN:
        assert res["verdict"] == "not_judgeable"


def equal_results(a: dict, b: dict) -> bool:
    if set(a) != set(b):
        return False
    for k in a:
        x, y = a[k], b[k]
        if isinstance(x, float) and isinstance(y, float) and math.isnan(x) and math.isnan(y):
            continue
        if isinstance(x, (list, tuple)) and isinstance(y, (list, tuple)):
            if [str(v) for v in x] != [str(v) for v in y]:
                return False
            continue
        if x != y:
            return False
    return True


@pytest.fixture
def h044_world(monkeypatch):
    world = World()
    for s in H044_FUNDS:
        world.generate(s)
    install(monkeypatch, world)
    return world


@pytest.fixture
def one_fund(monkeypatch):
    """One made-up fund, AAA, over five years ending at the validation end (the closed-form case)."""
    world = World(start="2017-01-03", end="2022-03-31")
    world.generate("AAA")
    install(monkeypatch, world)
    return world


# ====================================================================================================== 1. refusals
def test_refusals_are_valueerrors_with_a_plain_message_before_any_panel_is_built(tmp_path, monkeypatch):
    """B1 "Refusals": a missing edge, a card that cannot be read and an unknown engine raise ValueError (R1, R2)."""
    def no_panel(*a, **k):
        raise AssertionError("a panel was built for a card the check should have refused")
    monkeypatch.setattr(runner, "build_panel", no_panel)
    monkeypatch.setattr(panel_mod, "build_panel", no_panel)
    patch_aliases(monkeypatch, ORIGINAL_BUILD_PANEL, no_panel)
    monkeypatch.setattr(stock_panel, "build_stock_panel", no_panel)
    monkeypatch.setattr(store, "load", no_panel)
    db = make_ledger(tmp_path / "lab.db", usual_trials())
    no_edge = write_card(tmp_path / "H901-no-edge.md", power={**POWER_BLOCK})     # its power block has no edge either

    with pytest.raises(ValueError) as e:
        power.check(no_edge, None, sims=4, seed=0, ledger=db)
    assert "edge" in str(e.value).lower()

    with pytest.raises(ValueError) as e:
        power.check(tmp_path / "H999-not-there.md", 0.02, sims=4, seed=0, ledger=db)
    assert str(e.value).strip()

    bare = tmp_path / "H902-no-header.md"
    bare.write_text("id: H902\nNo YAML header here.\n")
    with pytest.raises(ValueError):
        power.check(bare, 0.02, sims=4, seed=0, ledger=db)

    broken = tmp_path / "H903-bad-yaml.md"
    broken.write_text("---\nid: [H903\ntitle: {unclosed\n---\nbody\n")
    with pytest.raises(ValueError):
        power.check(broken, 0.02, sims=4, seed=0, ledger=db)

    odd = write_card(tmp_path / "H904-odd-engine.md", id="H904", engine="crypto")
    with pytest.raises(ValueError) as e:
        power.check(odd, 0.02, sims=4, seed=0, ledger=db)
    assert "crypto" in str(e.value) or "engine" in str(e.value).lower()

    stock = copy_card(H037_CARD, tmp_path / "H905-stock.md", id="H905", power={**POWER_BLOCK})   # no sharpe_annual
    with pytest.raises(ValueError):
        power.check(stock, None, sims=4, seed=0, ledger=db)


# ====================================================================================================== 2. the result
def test_the_result_names_every_field_and_the_verdict_follows_the_threshold_and_g1(tmp_path, h044_world):
    """B1 "What it returns", on H044's card (read only) over a made-up twelve-year market (ten simulations)."""
    db = make_ledger(tmp_path / "lab.db", usual_trials())
    res = power.check(H044_CARD, 0.03, sims=10, seed=5, ledger=db)
    check_result_shape(res, 10)
    assert res["sims"] == 10 and res["seed"] == 5 and res["edge_annual"] == pytest.approx(0.03)
    assert res["family"] == FAMILY
    assert res["gates_version"] == "v2"                       # H044 declares gates: v2
    assert res["n_family"] == 6 + 1 + 4                       # six counted trials, itself, four neighbours
    assert as_days(res["window"]) == ["2010-01-04", config.VALIDATION_END]


def test_a_card_without_a_gates_field_is_judged_by_v1(tmp_path, one_fund):
    db = make_ledger(tmp_path / "lab.db")
    card = write_card(tmp_path / "H901.md")
    res = power.check(card, 0.02, sims=4, seed=1, ledger=db)
    check_result_shape(res, 4)
    assert res["gates_version"] == "v1" and res["n_family"] == 1          # empty ledger, no neighbours


def test_the_check_is_deterministic_for_a_given_seed(tmp_path, h044_world):
    db = make_ledger(tmp_path / "lab.db", usual_trials())
    a = power.check(H044_CARD, 0.08, sims=6, seed=11, ledger=db)
    b = power.check(H044_CARD, 0.08, sims=6, seed=11, ledger=db)
    assert equal_results(a, b), f"two runs with seed 11 differ:\n{a}\n{b}"


# ====================================================================================================== 3. the ledger
def test_n_family_counts_the_familys_trials_and_the_ledger_is_only_read(tmp_path, h044_world, monkeypatch):
    """B1 G9: n_family = ledger.count_trials(family) + 1 + neighbours; the ledger is opened mode=ro and never changed;
    section 0: power.py calls no ledger or report writer."""
    db = make_ledger(tmp_path / "lab.db", usual_trials())
    before = sha(db)
    opened = []
    connect = sqlite3.connect

    def spy_connect(database, *a, **k):
        opened.append((os.fsdecode(database) if isinstance(database, (str, bytes, os.PathLike)) else repr(database),
                       bool(k.get("uri")) or (len(a) > 6 and bool(a[6]))))
        return connect(database, *a, **k)
    monkeypatch.setattr(sqlite3, "connect", spy_connect)

    def writer(name):
        def refuse(*a, **k):
            raise AssertionError(f"the power check called the writer {name}")
        return refuse
    for mod, names in ((ledger, WRITERS["ledger"]), (runner, WRITERS["runner"]),
                       (stock_runner, WRITERS["stock_runner"])):
        for name in names:
            monkeypatch.setattr(mod, name, writer(f"{mod.__name__}.{name}"))

    res = power.check(H044_CARD, 0.05, sims=4, seed=2, ledger=db)
    assert res["n_family"] == 6 + 1 + 4
    assert sha(db) == before
    assert not list(tmp_path.glob("lab.db-*")), "a journal or WAL file appeared beside the ledger"
    mine = [(d, uri) for d, uri in opened if str(db) in d or db.name in d]
    assert mine, "the ledger given was never opened"
    assert all("mode=ro" in d and uri for d, uri in mine), f"the ledger was not opened read-only: {mine}"


def test_without_a_ledger_argument_the_check_reads_config_db_path_at_call_time(tmp_path, h044_world, monkeypatch):
    db = make_ledger(tmp_path / "elsewhere" / "lab.db", usual_trials()[:3])       # three counted trials
    monkeypatch.setattr(config, "DB_PATH", db)
    res = power.check(H044_CARD, 0.05, sims=3, seed=0)
    assert res["n_family"] == 3 + 1 + 4


def test_a_ledger_that_does_not_exist_is_refused_and_not_created(tmp_path, h044_world):
    """R4: no count of zero trials from a ledger that is not there (its folder exists, so a writable open would
    create the file)."""
    missing = tmp_path / "lab-that-is-not-there.db"
    with pytest.raises(Exception):
        power.check(H044_CARD, 0.05, sims=3, seed=0, ledger=missing)
    assert not missing.exists() and not list(tmp_path.glob("lab-that-is-not-there.db*"))


def test_the_familys_recorded_sharpe_values_set_g9s_bar(tmp_path, h044_world):
    """B1 G9 reads family_sharpes from the ledger: the same count with a chance-sized spread lets a large edge through
    G9, and a huge spread (a bar no rule can reach) stops it."""
    calm = make_ledger(tmp_path / "calm.db", [(f"H70{i}", FAMILY, "baseline", 0.01) for i in range(6)])
    wide = make_ledger(tmp_path / "wide.db", [(f"H70{i}", FAMILY, "baseline", 0.3 * (-1) ** i) for i in range(6)])
    a = power.check(H044_CARD, 0.30, sims=6, seed=4, ledger=calm)
    b = power.check(H044_CARD, 0.30, sims=6, seed=4, ledger=wide)
    assert a["n_family"] == b["n_family"] == 6 + 1 + 4
    assert a["p_g9"] >= 0.8 and b["p_g9"] == 0.0 and b["verdict"] == "not_judgeable"


UNMISTAKABLE_WRITERS = {"upsert_hypothesis", "set_status", "record_trial", "record_lockbox", "record_verdict",
                        "add_paper", "_write_report", "write_daily", "write_spreads_snapshot"}


def test_power_py_imports_no_ledger_or_report_writer():
    """B2: "power.py must not import the report or ledger writers" (read in its source): no writer imported from the
    ledger, the runners or the reports, no ledger.connect / runner.<writer> call, no name that only a writer has."""
    tree = ast.parse(Path(power.__file__).read_text())
    bad = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[-1]
            got = {a.name for a in node.names}
            if mod in WRITERS:
                bad |= {f"{mod}.{n}" for n in got & set(WRITERS[mod])}
            if "reports" in (node.module or "").split(".") or (node.module in (None, "qlab") and "reports" in got):
                bad.add(f"import from {node.module or '.'}: {sorted(got)}")
            bad |= got & UNMISTAKABLE_WRITERS
        elif isinstance(node, ast.Import):
            bad |= {a.name for a in node.names if a.name.startswith("qlab.reports")}
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in WRITERS:
            if node.attr in WRITERS[node.value.id]:
                bad.add(f"{node.value.id}.{node.attr}")
        elif isinstance(node, ast.Name) and node.id in UNMISTAKABLE_WRITERS:
            bad.add(node.id)
    assert not bad, f"power.py names ledger or report writers: {sorted(bad)}"


def common_shift(synthetic_col: np.ndarray, real_col: np.ndarray) -> float:
    """The one constant c with synthetic = real[source] + c for most sessions: the most common difference between a
    synthetic value and any real value (the right c is shared by every session; any other difference is unique)."""
    x = synthetic_col[np.isfinite(synthetic_col)]
    y = real_col[np.isfinite(real_col)]
    d = np.round((x[:, None] - y[None, :]) * 1e11).astype(np.int64)
    vals, counts = np.unique(d, return_counts=True)
    return float(vals[counts.argmax()]) / 1e11


def nearest(values: np.ndarray, real_col: np.ndarray, tol: float = 1e-9) -> np.ndarray:
    """For each value, the index of the real value within tol of it, or -1."""
    order = np.argsort(real_col)
    srt = real_col[order]
    out = np.full(len(values), -1)
    for i, v in enumerate(values):
        if not np.isfinite(v):
            continue
        k = int(np.searchsorted(srt, v))
        for j in (k - 1, k):
            if 0 <= j < len(srt) and abs(srt[j] - v) <= tol:
                out[i] = order[j]
                break
    return out


# ====================================================================================================== 4. the method
def test_synthetic_panels_resample_whole_sessions_in_blocks_and_keep_the_calendar_vix_and_rates(tmp_path,
                                                                                                monkeypatch):
    """B1 step 2 on a made-up two-fund market, edge 0 (so each synthetic session's returns are a real session's):
    each synthetic session takes both segments of both funds from one real session (whole sessions, every symbol
    together); consecutive synthetic sessions continue a block about 90% of the time (a stationary bootstrap with a
    mean block of 10); the sessions, VIX and the rate stay real (R5); prices start on the real scale (R6)."""
    world = World(vary_aux=True)
    world.generate("AAA")
    world.generate("BBB", night_sd=0.005, day_sd=0.012)
    install(monkeypatch, world)
    real = world.window(["AAA", "BBB"])
    spy = spy_engine(monkeypatch, real)
    card = write_card(tmp_path / "H906.md", id="H906", params={"funds": ["AAA", "BBB"], "first_month": 11,
                                                               "last_month": 4}, benchmarks=["AAA"])
    res = power.check(card, 0.0, sims=4, seed=8, ledger=make_ledger(tmp_path / "lab.db"))
    check_result_shape(res, 4)
    assert spy.calls >= 4, "the lab's engine was not run once a simulation"
    rd_real = real.r_day().to_numpy(float)
    rn_real = real.r_night().to_numpy(float)
    source = {round(float(v), 10): i for i, v in enumerate(rd_real[:, 0])}
    looked = 0
    for p, _, _ in spy.panels:
        if len(p.sessions) != len(real.sessions):
            continue
        looked += 1
        assert p.sessions.equals(real.sessions), "a synthetic panel's dates are not the window's"
        assert np.allclose(p.aux["VIX"].reindex(real.sessions).to_numpy(float), real.aux["VIX"].to_numpy(float))
        assert np.allclose(p.aux["RF"].reindex(real.sessions).fillna(0.0).to_numpy(float),
                           real.aux["RF"].fillna(0.0).to_numpy(float))
        c0 = p.fields["c"].iloc[0].to_numpy(float)
        assert np.all(np.abs(c0 / real.fields["c"].iloc[0].to_numpy(float) - 1.0) < 0.10)
        rd = p.r_day()[["AAA", "BBB"]].to_numpy(float)
        rn = p.r_night()[["AAA", "BBB"]].to_numpy(float)
        # Each series' nights and days are moved by one constant each, so that a night less its T-bill interest
        # averages what a day does (BUILD-SPEC.md, Answers 2): a session's returns are a real session's up to that
        # constant. Find the constant as the one difference shared by every session, then match sessions exactly.
        shift0 = common_shift(rd[1:, 0], rd_real[:, 0])
        src = np.array([source.get(round(float(v - shift0), 10), -1) for v in rd[:, 0]])
        if (src[1:] < 0).mean() > 0.01:        # rounding at the tenth digit: match the nearest real value instead
            src = nearest(rd[:, 0] - shift0, rd_real[:, 0])
        assert (src[1:] >= 0).mean() > 0.99, "synthetic day returns are not the window's own sessions"
        ok = src >= 0
        d1 = rd[ok, 1] - rd_real[src[ok], 1]
        assert np.allclose(d1, d1.mean(), atol=1e-10), "the second fund came from another session"
        both = ok & np.isfinite(rn[:, 0]) & np.isfinite(rn_real[np.clip(src, 0, None), 0])
        both[0] = False
        dn = rn[both] - rn_real[src[both]]
        assert np.allclose(dn, dn.mean(axis=0), atol=1e-10), "the night came from another session"
        pairs = ok[1:] & ok[:-1]
        cont = ((src[1:] - src[:-1]) % len(real.sessions) == 1)[pairs].mean()
        assert 0.85 <= cont <= 0.95, f"blocks continue {cont:.1%} of the time, not about 90% (mean block 10)"
    assert looked >= 4


def test_the_planted_edge_is_edge_annual_a_year_of_extra_pnl(tmp_path, monkeypatch):
    """B1 step 4: on a market that barely moves, the rule's planted P&L on each synthetic panel is edge_annual a year
    (less the lab's costs), measured by the lab's engine on the panels the check made."""
    world = World(night_sd=1e-6, day_sd=1e-6)
    world.generate("AAA")
    install(monkeypatch, world)
    spy = spy_engine(monkeypatch, world.window(["AAA"]))
    card = write_card(tmp_path / "H907.md", id="H907")
    power.check(card, 0.08, sims=3, seed=3, ledger=make_ledger(tmp_path / "lab.db"))
    real_w = world.window(["AAA"])
    rule = incubator.make("halloween_funds", {"funds": ["AAA"], "first_month": 11, "last_month": 4})
    wn, wd = rule.weights(real_w)
    measured = []
    for p, _, _ in list(spy.panels):
        if len(p.sessions) != len(real_w.sessions):
            continue
        res = ORIGINAL_RUN_BACKTEST(wn, wd, p, engine.CostModel())
        gross = float(res.daily_gross_excess.mean() * config.TRADING_DAYS)
        measured.append(gross)
    assert measured, "no synthetic panel reached the engine"
    # The check runs the engine twice a simulation: once on the made-up panel to read the positions it plants on, and
    # once on the planted panel (BUILD-SPEC.md, Answers 13). Every panel is one or the other, and each simulation has
    # its planted one.
    planted = [got for got in measured if got == pytest.approx(0.08, rel=0.10)]
    unplanted = [got for got in measured if abs(got) < 0.004]
    assert len(planted) >= 3, f"planted P&L a year on each panel: {[round(g, 4) for g in measured]}"
    assert len(planted) + len(unplanted) == len(measured), f"a panel is neither: {[round(g, 4) for g in measured]}"


# ====================================================================================================== 5. the guard
def test_the_engine_never_runs_on_the_real_window_and_never_past_the_validation_end(tmp_path, h044_world,
                                                                                    monkeypatch):
    """B2, first half (R9): the engine is patched to raise on any panel whose returns are the real window's."""
    real = h044_world.window(H044_FUNDS)
    spy = spy_engine(monkeypatch, real, keep=True)
    res = power.check(H044_CARD, 0.05, sims=5, seed=6, ledger=make_ledger(tmp_path / "lab.db", usual_trials()))
    check_result_shape(res, 5)
    assert spy.on_real == 0
    assert spy.calls >= 5, "the lab's engine was not run once a simulation"
    last = pd.Timestamp(config.VALIDATION_END)
    assert all(p.sessions[-1] <= last for p, _, _ in spy.panels), "a backtest saw a lockbox session"


def test_a_strong_real_edge_is_invisible_to_the_check(tmp_path, monkeypatch):
    """B2, second half: the made-up "real" market gives the rule a large real edge (t about 8 on its own window),
    with no drift overall. The check plants nothing (edge 0), so if it used only synthetic returns, G2 (v1, t >= 2)
    passes about as often as chance allows; had it used the real returns, every simulation would pass."""
    world = World()
    rule = incubator.make("halloween_funds", {"funds": ["AAA"], "first_month": 11, "last_month": 4})
    held = np.asarray(rule.in_season(world.sessions), dtype=bool)
    rng = np.random.default_rng(99)
    rn = rng.normal(0.0, 0.006, len(world.sessions))
    rd = rng.normal(0.0, 0.010, len(world.sessions)) + np.where(held, 0.0025, -0.0025)
    world.set("AAA", rn, rd)
    install(monkeypatch, world)
    real = world.window(["AAA"])
    wn, wd = rule.weights(real)
    real_t = stats.hac_tstat(ORIGINAL_RUN_BACKTEST(wn, wd, real, engine.CostModel()).daily_excess.to_numpy())
    assert real_t > 5.0, "the made-up real edge is not strong enough to make the point"
    spy = spy_engine(monkeypatch, real, keep=False)
    card = write_card(tmp_path / "H908.md", id="H908")
    res = power.check(card, 0.0, sims=30, seed=12, ledger=make_ledger(tmp_path / "lab.db"))
    check_result_shape(res, 30)
    assert spy.on_real == 0
    assert res["p_g2"] <= 0.25, f"p_g2 {res['p_g2']}: the real edge leaked into the simulations"
    assert res["p_all"] <= 0.20


# ====================================================================================================== 6. calibration
def test_the_closed_form_case_matches_normal_theory_at_three_edge_sizes(tmp_path, one_fund):
    """B3: one made-up fund, iid normal nights and days, a fixed on/off pattern (November to April), v1 with t hurdle
    2.0: the simulated p_g2 is within 0.10 of Phi(mean * sqrt(years) / sigma - hurdle), through the module's own
    check (160 simulations at each edge)."""
    real = one_fund.window(["AAA"])
    rule = incubator.make("halloween_funds", {"funds": ["AAA"], "first_month": 11, "last_month": 4})
    wn, _ = rule.weights(real)
    held = wn["AAA"].to_numpy(float) > 0
    rn, rd = (one_fund.returns["AAA"][0][: len(real.sessions)], one_fund.returns["AAA"][1][: len(real.sessions)])
    day = (1.0 + rn[1:]) * (1.0 + rd[1:]) - 1.0                 # every session of the window but the first
    p_held = held.mean()
    sigma = math.sqrt(p_held) * float(day.std(ddof=1)) * math.sqrt(config.TRADING_DAYS)
    years = len(real.sessions) / config.TRADING_DAYS
    changes = int(np.abs(np.diff(np.r_[0.0, held.astype(float)])).sum())
    cost = changes * engine.CostModel().side_cost("AAA") / years
    nd = NormalDist()
    db = make_ledger(tmp_path / "lab.db")
    card = write_card(tmp_path / "H909.md", id="H909")
    for k, target in enumerate((0.15, 0.40, 0.85)):
        mean = (gates.T_REPLICATION + nd.inv_cdf(target)) * sigma / math.sqrt(years)
        edge = mean + cost
        theory = nd.cdf(mean * math.sqrt(years) / sigma - gates.T_REPLICATION)
        res = power.check(card, edge, sims=160, seed=20 + k, ledger=db)
        assert abs(res["p_g2"] - theory) <= 0.10, \
            f"edge {edge:.4f}: simulated p_g2 {res['p_g2']:.3f}, normal theory {theory:.3f}"


def test_zero_edge_on_h044s_card_is_rarely_passed(tmp_path, h044_world):
    """B3 "Zero edge": H044's card (read only) on a made-up market, 30 simulations: p_all at most 0.10."""
    res = power.check(H044_CARD, 0.0, sims=30, seed=0, ledger=make_ledger(tmp_path / "lab.db", usual_trials()))
    check_result_shape(res, 30)
    assert res["p_all"] <= 0.10
    assert res["verdict"] == "not_judgeable"


def test_a_large_edge_on_h044s_card_is_nearly_always_passed_and_judgeable(tmp_path, h044_world):
    """B3 "A large edge": 30% a year, 30 simulations: p_all at least 0.90; the window holds twelve years and 65 trades,
    so G1 is met and the verdict is judgeable."""
    res = power.check(H044_CARD, 0.30, sims=30, seed=1, ledger=make_ledger(tmp_path / "lab.db", usual_trials()))
    check_result_shape(res, 30)
    assert res["p_all"] >= 0.90
    assert bool(res["g1_ok"]) is True and res["verdict"] == "judgeable"


def test_g1_decides_the_verdict_when_the_window_is_too_short(tmp_path, one_fund):
    """B1: verdict is judgeable only when p_all >= POWER_MIN AND g1_ok; five years and about six trades fail G1."""
    card = write_card(tmp_path / "H910.md", id="H910")
    res = power.check(card, 0.40, sims=10, seed=2, ledger=make_ledger(tmp_path / "lab.db"))
    check_result_shape(res, 10)
    assert res["p_all"] >= budget.POWER_MIN, "a 40% edge should pass the three gates in most simulations"
    assert bool(res["g1_ok"]) is False and res["verdict"] == "not_judgeable"


# ====================================================================================================== 7. stock cards
def analytic_g9(sharpe: float, first: str, last: str, n_trials: int, srs: list[float]) -> tuple[float, float]:
    """A2's bar on the card's window (R8) and p_g9 = Phi((sharpe - bar) * sqrt(years))."""
    sessions = len(cal.sessions(first, last))
    var = max(1.0 / (sessions - 1), float(np.var(srs, ddof=1)) if len(srs) > 1 else 0.0)
    emax = stats.expected_max_sharpe(n_trials, var)
    bar = (emax + NormalDist().inv_cdf(0.95) / math.sqrt(sessions - 1)) * math.sqrt(config.TRADING_DAYS)
    years = sessions / config.TRADING_DAYS
    return bar, NormalDist().cdf((sharpe - bar) * math.sqrt(years))


def forbid_returns(monkeypatch) -> None:
    def refuse(*a, **k):
        raise AssertionError("a stock or long-short card's returns or panel were computed: nothing is simulated")
    for mod, name in ((runner, "build_panel"), (panel_mod, "build_panel"), (store, "load"),
                      (stock_panel, "build_stock_panel"), (stock_runner, "build_panel"), (engine, "run_backtest"),
                      (runner, "run_backtest"), (runner, "evaluate")):
        monkeypatch.setattr(mod, name, refuse)


@pytest.mark.parametrize("source,new_id", [(H037_CARD, "H911"), (H043_CARD, "H912")], ids=["stocks", "long-short"])
def test_stock_and_long_short_cards_get_the_analytic_g9_answer_and_nothing_is_simulated(tmp_path, monkeypatch, source,
                                                                                       new_id):
    """B1 "Stock and long-short cards" (R7, R8): p_g2 and p_g3 are None, and
    p_all = p_g9 = Phi((sharpe - bar) * sqrt(years))
    with A2's bar on the card's own window and family; no panel is built and the engine never runs."""
    meta = card_meta(source)
    fam = meta["family"]
    srs = [0.02, -0.01, 0.03, 0.0, 0.015]
    db = make_ledger(tmp_path / "lab.db", [(f"H60{i}", fam, "baseline", sr) for i, sr in enumerate(srs)]
                     + [("H699", fam, "lockbox", 0.5), ("H698", "carry", "baseline", 0.4)])
    first, last = [str(x) for x in meta["scored_pre_lockbox"]]
    n_trials = len(srs) + 1 + len(meta.get("neighbors") or [])
    bar, _ = analytic_g9(1.0, first, last, n_trials, srs)
    sharpe = round(bar + 0.2, 4)
    _, want = analytic_g9(sharpe, first, last, n_trials, srs)
    card = copy_card(source, tmp_path / f"{new_id}.md", id=new_id, power={**POWER_BLOCK, "sharpe_annual": sharpe})
    forbid_returns(monkeypatch)
    # a stock card's Sharpe ratio is its own argument, never the edge's (BUILD-SPEC.md, Answers 11)
    res = power.check(card, None, sims=50, seed=0, ledger=db, sharpe_annual=sharpe)
    check_result_shape(res, 50, simulated=False)
    assert res["p_g2"] is None and res["p_g3"] is None
    assert res["p_all"] == res["p_g9"]
    assert res["p_g9"] == pytest.approx(want, abs=0.02), f"bar {bar:.3f}: want p_g9 {want:.3f}"
    assert res["n_family"] == n_trials and res["family"] == fam
    assert as_days(res["window"]) == [first, last]
    m = res["method"]
    assert "G2" in m and "G3" in m and "not simulated" in m.lower()


def test_a_stock_card_far_below_its_bar_is_not_judgeable(tmp_path, monkeypatch):
    db = make_ledger(tmp_path / "lab.db")
    card = copy_card(H037_CARD, tmp_path / "H913.md", id="H913", power={**POWER_BLOCK, "sharpe_annual": 0.4})
    forbid_returns(monkeypatch)
    res = power.check(card, None, sims=50, seed=0, ledger=db, sharpe_annual=0.4)
    assert res["p_all"] < 0.05 and res["verdict"] == "not_judgeable"


# ====================================================================================================== 8. the command
def run_command(argv: list[str]):
    """`qlab power ...` through the module's own register(sub), as qlab/cli.py's module loop calls it."""
    ap = argparse.ArgumentParser(prog="qlab")
    sub = ap.add_subparsers(dest="cmd", required=True)
    power.register(sub)
    args = ap.parse_args(["power", *argv])
    handler = getattr(args, "fn", None) or getattr(args, "func")
    return handler(args)


@pytest.fixture
def register_home(tmp_path, monkeypatch):
    """A temporary lab home with its own register (refused: []), its own ledger and the families file (when the
    real one exists, read only). The real register is snapshotted so the test can show it never changed."""
    home = tmp_path / "lab"
    (home / "research" / "memory").mkdir(parents=True)
    (home / "var").mkdir()
    families = REPO / "research" / "memory" / "families.yaml"
    if families.exists():
        (home / "research" / "memory" / "families.yaml").write_text(families.read_text())
    reg = home / "research" / "memory" / "not-judgeable.yaml"
    reg.write_text("refused: []\n")
    db = make_ledger(home / "var" / "lab.db", usual_trials())
    for name, value in (("ROOT", home), ("RESEARCH", home / "research"), ("VAR", home / "var"),
                        ("DB_PATH", db), ("LOGS", home / "var" / "logs"), ("REPORTS", home / "reports")):
        monkeypatch.setattr(config, name, value)
    monkeypatch.setattr(budget, "NOT_JUDGEABLE_FILE", reg)
    monkeypatch.setattr(power, "NOT_JUDGEABLE_FILE", reg, raising=False)
    for name, value in list(vars(power).items()):          # the register's path under any name power.py gave it
        if isinstance(value, (str, Path)) and str(value) and Path(value) == ORIGINAL_REGISTER:
            monkeypatch.setattr(power, name, reg)
    real_before = REGISTER.read_bytes() if REGISTER.exists() else None
    yield home, reg, db
    assert (REGISTER.read_bytes() if REGISTER.exists() else None) == real_before, "the real register changed"


def refused(reg: Path) -> list[dict]:
    data = yaml.safe_load(reg.read_text()) or {}
    assert isinstance(data, dict) and isinstance(data.get("refused"), list), f"not a register: {reg.read_text()!r}"
    return data["refused"]


def test_refuse_appends_one_entry_with_the_named_fields_and_never_touches_the_ledger(register_home, monkeypatch,
                                                                                     capsys):
    """B4 (R3, R10): a card that cannot be judged (three years, G1 fails) with --refuse at the default simulations."""
    home, reg, db = register_home
    world = World(start="2019-01-02", end="2022-03-31")
    world.generate("AAA")
    install(monkeypatch, world)
    card = write_card(home / "research" / "hypotheses" / "H914-short.md", id="H914",
                      title="Made-up three-year card, too short to judge")
    led_before = sha(db)
    day_before = date.today()
    run_command([str(card), "--edge", "0.5", "--seed", "7", "--ledger", str(db), "--refuse"])
    day_after = date.today()
    capsys.readouterr()
    rows = refused(reg)
    assert len(rows) == 1, rows
    e = rows[0]
    assert set(REGISTER_FIELDS) <= set(e), f"missing {sorted(set(REGISTER_FIELDS) - set(e))}"
    assert str(e["date"])[:10] in {day_before.isoformat(), day_after.isoformat()}     # a run across midnight too
    got = Path(str(e["card"]))
    assert (got if got.is_absolute() else Path(config.ROOT) / got).resolve() == card.resolve()
    assert e["title"] == "Made-up three-year card, too short to judge" and e["family"] == FAMILY
    assert float(e["edge_annual"]) == pytest.approx(0.005)
    for k in ("p_all", "p_g2", "p_g3", "p_g9"):
        assert 0.0 <= float(e[k]) <= 1.0
    assert str(e["reason"]).strip() and str(e["code_sha"]).strip()
    assert sha(db) == led_before, "the register run wrote to the ledger"

    first = dict(e)
    run_command([str(card), "--edge", "0.5", "--seed", "8", "--ledger", str(db), "--refuse"])
    rows = refused(reg)
    assert len(rows) == 2 and rows[0] == first, "the register is append-only: the first entry must stay as it was"
    assert sha(db) == led_before


def test_refuse_writes_nothing_for_a_judgeable_card_and_says_so(register_home, monkeypatch, capsys):
    """B4: one made-up fund, the last three sessions of each month over eleven and a half years (about 140 trades),
    with a 50% edge: judgeable, so --refuse writes nothing and the output says so."""
    home, reg, db = register_home
    world = World(start="2010-07-01", end="2022-03-31")
    world.generate("AAA")
    install(monkeypatch, world)
    card = write_card(home / "research" / "hypotheses" / "H915-month-end.md", id="H915",
                      strategy="month_end_window", params={"symbol": "AAA", "window": 3, "skip_last": 0})
    before, led_before = reg.read_bytes(), sha(db)
    run_command([str(card), "--edge", "50", "--seed", "3", "--ledger", str(db), "--refuse"])
    out = capsys.readouterr()
    text = out.out + out.err
    assert reg.read_bytes() == before, "a judgeable card was written to the register"
    assert sha(db) == led_before
    assert "judgeable" in text.lower()
    assert re.search(r"nothing|not (been )?(written|recorded|added|refused|appended|entered)|no entry|unchanged|"
                     r"not in the register", text, re.I), text[-500:]


def test_without_refuse_nothing_is_written_even_when_not_judgeable(register_home, monkeypatch, capsys):
    home, reg, db = register_home
    world = World(start="2019-01-02", end="2022-03-31")
    world.generate("AAA")
    install(monkeypatch, world)
    card = write_card(home / "research" / "hypotheses" / "H916-short.md", id="H916")
    before, led_before = reg.read_bytes(), sha(db)
    run_command([str(card), "--edge", "0.5", "--sims", "6", "--seed", "1", "--ledger", str(db)])
    assert reg.read_bytes() == before and sha(db) == led_before
    assert sorted(p.name for p in (home / "research" / "memory").iterdir()) == sorted(
        ["not-judgeable.yaml"] + (["families.yaml"] if (REPO / "research" / "memory" / "families.yaml").exists()
                                  else []))


def test_the_committed_register_is_a_list_of_refused_ideas():
    """B4 and the "Owns" list: research/memory/not-judgeable.yaml exists and holds `refused:`, a list (empty when
    built; any later entry has the named fields). Only its form is checked, never its current content."""
    data = yaml.safe_load(REGISTER.read_text()) or {}
    assert isinstance(data, dict) and isinstance(data.get("refused"), list)
    for e in data["refused"]:
        assert set(REGISTER_FIELDS) <= set(e)


def test_the_lead_wires_power_into_the_command_line():
    """Part E: `qlab power` reaches register(sub) through qlab/cli.py's module loop (read in its source only)."""
    src = (REPO / "qlab" / "cli.py").read_text()
    loops = re.findall(r"for name in \(([^)]*)\):", src)
    assert any('"power"' in body or "'power'" in body for body in loops), "qlab/cli.py does not register power"
