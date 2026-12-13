"""Support code for the blind tests of the stack bot, card H043's shadow bot (tests/test_stackbot_spec.py).

Written from research/drafts/stack-2/BOT-SPEC.md (aba09bc), research/drafts/stack-2/BOT-SPEC-DECISIONS.md (616dfd9),
which wins over the spec, and the card research/hypotheses/H043-long-short-stock-stack.md, which wins over both; and
from the research code the bot calls (qlab/stocks/ls_data.py, ls_engine.py, ls_twins.py, qlab/strategies/stack2.py)
and the existing hooks (qlab/live/tick.py, qlab/stockbot, qlab/optionsbot), all at 616dfd9. The builder's branch was
never read.

Four parts.

1. Safety. `guards()` (autouse in the test module, and around every module-scoped run): socket connects and every
   requests entry point fail the test, qlab.data.minute._get (the bot's only network path, rule R1) and the key
   readers fail the test, the Alpaca and Discord variables are removed from the environment. Every bot works in a
   throwaway project home (`Home`: QLAB_HOME pointed at a temporary folder, qlab.config reloaded); the live folder
   is never a test's home.

2. Made-up worlds. A World holds exactly the fields of LSData (sessions, keys, O, H, L, C, V, night, day, split,
   dividend, spin_value, has_bar, U, rank, sector, funds, rf, month_ranks) on the real XNYS calendar, from 2025 to
   2027 so that every session the bot books is after 2026-11-27 (rule R5). No real price is read anywhere. Scenario
   functions shape a world (a halt, a stop, a failure, a Rule 201 day, a split and a dividend, a missing fund bar).

3. Adapters. The spec fixes the module and class names (section 4), the ledger's table names (section 12), the line's
   text (13.1, Appendix B) and the command names (16). It leaves open how a StackBot is told to run at a given time,
   what status() returns, the ledger's exact column names and the signatures of dollars(), fills() and draw(). Every
   such guess lives here, in one place, and fails with a message that starts with "[adapter]" when it cannot find
   what it looks for. Readings are listed in tests/STACKBOT_TEST_NOTES.md.

4. The oracle: the research code itself (LSStockStack.all_decisions, held_weights, targets; ls_engine.run_ls) for the
   book, as the spec says the book is "the backtest's arithmetic applied forward" (section 0, 10.4); a reference draw
   written from section 9.3 and the lead's decision 3 for the control; the dollar chain of 10.2 for the equity; and
   the line of 13.1. Where a world sits within float noise of a boundary or on a point the spec leaves open, the
   oracle raises Ambiguous: the world is changed, never the expected answer.
"""
from __future__ import annotations

import contextlib
import copy
import dataclasses
import hashlib
import importlib
import importlib.util
import inspect
import json
import math
import os
import re
import shutil
import socket
import sqlite3
import sys
import time
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal

REPO = Path(__file__).resolve().parents[1]
LIVE = Path("/Users/ishanv/coinflip-lab")                     # the live folder: never a test's home
CARD_REL = "research/hypotheses/H043-long-short-stock-stack.md"
CARD = REPO / CARD_REL
NY = "America/New_York"
SLEEVES = ("SP06", "SP11", "SP12", "SP19", "SP27", "SE05", "N1", "N2", "N3")      # card R6's order
MONTHLY = tuple(s for s in SLEEVES if s != "N2")
SECTORS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
SIGNAL_FUNDS = ("SPY", "IEF", "HYG", "GLD", "USO", "UUP") + SECTORS             # spec Appendix A
ALPACA_FUNDS = ("USO", "UUP")                                                     # decisions item 2: from the feed
STORED_FUNDS = tuple(f for f in SIGNAL_FUNDS if f not in ALPACA_FUNDS)           # decisions item 2: stored files
STACK_BOOK_WORDS = ("stack", "card's")        # Appendix B's {book} for the stack book (open in the spec; the build's)
START = "2026-12-15"                                                              # spec section 5
CAPITAL = 10_000.0
BAND = 0.0002
TOL = 1e-12
FAR_FUTURE = "2099-01-01T00:00:00+00:00"
WORLD_START, WORLD_END = "2025-01-02", "2027-12-03"
_MISSING = object()


class Ambiguous(AssertionError):
    """The world sits on a point the spec leaves open, or within float noise of a boundary: change the world."""


# ====================================================================================================== the build's names
def new(module: str, *names: str):
    """A module the build adds, or names in it, imported when a test runs (spec sections 3 and 4). A missing one
    raises ImportError naming it, so every test fails on import until the build exists."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        raise ImportError(f"{module} is not built yet (BOT-SPEC sections 3 and 4): {exc}") from exc
    if not names:
        return mod
    out = []
    for name in names:
        if not hasattr(mod, name):
            raise ImportError(f"{module}.{name} is not built yet (BOT-SPEC section 4)")
        out.append(getattr(mod, name))
    return out[0] if len(out) == 1 else tuple(out)


def built() -> None:
    """Every test starts here: the stack bot's package must exist."""
    new("qlab.stackbot")


def NY_(text) -> pd.Timestamp:
    """The spec's NY(text) (section 17): a New York time."""
    return pd.Timestamp(text, tz=NY)


def day(x) -> str:
    """A session as 'YYYY-MM-DD' (from a string, a Timestamp or a stored ISO text)."""
    return f"{pd.Timestamp(str(x)[:10] if isinstance(x, str) else x):%Y-%m-%d}"


def S(x) -> pd.Timestamp:
    return pd.Timestamp(day(x))


def nxt(x) -> pd.Timestamp:
    return pd.Timestamp(cal.next_session(S(x)))


def prv(x) -> pd.Timestamp:
    return pd.Timestamp(cal.previous_session(S(x)))


def run_time(s) -> pd.Timestamp:
    """The run of s is due at its close plus 17 minutes (spec 6.2)."""
    return cal.session_close(S(s)) + pd.Timedelta(minutes=17)


def latest_due(now) -> pd.Timestamp:
    """The latest session whose run time (close + 17 min) is at or before `now` (spec 6.2)."""
    now = pd.Timestamp(now).tz_convert(NY)
    d = now.tz_localize(None).normalize()
    s = d if cal.is_session(d) else pd.Timestamp(cal.previous_session(d))
    while run_time(s) > now:
        s = pd.Timestamp(cal.previous_session(s))
    return S(s)


def deadline(s) -> pd.Timestamp:
    """decision_deadline(s) = open(s+1) - 100 minutes (spec 6.2)."""
    return cal.session_open(nxt(s)) - pd.Timedelta(minutes=100)


def is_me(s) -> bool:
    return nxt(s).to_period("M") != S(s).to_period("M")


def is_we(s) -> bool:
    a, b = S(s), nxt(s)
    return (a - pd.Timedelta(days=a.weekday())) != (b - pd.Timedelta(days=b.weekday()))


def sleeves_of(s) -> tuple:
    me, we = is_me(s), is_we(s)
    return tuple(x for x in SLEEVES if (x == "N2" and we) or (x != "N2" and me))


def hhmm(ts) -> str:
    return pd.Timestamp(ts).tz_convert(NY).strftime("%H:%M")


# ====================================================================================================== safety
class NetworkTripped(BaseException):
    """Raised by the tripwire. A BaseException, so an `except Exception` in the code under test cannot swallow it."""


@contextlib.contextmanager
def guards():
    """Spec section 17: socket.socket.connect and requests.Session.request fail the test (with the other ways out);
    qlab.data.minute._get, the bot's only network path, and the key readers fail it too; no Alpaca or Discord
    variable is left in the environment. Attempts are recorded and checked when the block ends."""
    import requests
    from qlab.data import minute
    from qlab.execution import alpaca_paper
    from qlab.notify import discord
    attempts: list[str] = []

    def trip(what):
        def fail(*args, **kwargs):
            attempts.append(what)
            raise NetworkTripped(f"a test reached for the network or a key through {what}")
        return fail

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(socket.socket, "connect", trip("socket.socket.connect"))
        mp.setattr(socket.socket, "connect_ex", trip("socket.socket.connect_ex"))
        mp.setattr(socket, "create_connection", trip("socket.create_connection"))
        mp.setattr(requests.Session, "request", trip("requests.Session.request"))
        for name in ("request", "get", "post", "put", "delete", "patch", "head"):
            mp.setattr(requests, name, trip(f"requests.{name}"))
        mp.setattr(minute, "_get", trip("qlab.data.minute._get"))
        mp.setattr(minute, "_credentials", trip("qlab.data.minute._credentials"))
        real_env = set()
        for q in (REPO / ".env", LIVE / ".env"):
            real_env.add(q)
            with contextlib.suppress(OSError):
                real_env.add(q.resolve())

        def guarded(what, real):
            def read(path):
                q = Path(path).expanduser()
                try:
                    rq = q.resolve()
                except OSError:
                    rq = q
                if q in real_env or rq in real_env:
                    attempts.append(what)
                    raise NetworkTripped(f"a test read the lab's real keys file {q} through {what}")
                return real(path)
            return read
        mp.setattr(minute, "_env_file_values", guarded("minute._env_file_values", minute._env_file_values))
        mp.setattr(alpaca_paper, "_read_env_file", guarded("alpaca_paper._read_env_file", alpaca_paper._read_env_file))
        mp.setattr(discord, "_read_env_file", guarded("discord._read_env_file", discord._read_env_file))
        for name in ("ALPACA_PAPER_KEY_ID", "ALPACA_PAPER_SECRET_KEY", "APCA_API_KEY_ID", "APCA_API_SECRET_KEY",
                     "DISCORD_WEBHOOK_URL"):
            mp.delenv(name, raising=False)
        yield attempts
    assert not attempts, f"the test reached for the network or a key: {attempts}"


def patch_everywhere(mp, module: str, name: str, replacement) -> object:
    """Replace `module.name` and every binding of the same object in the loaded qlab.stackbot modules (a build that
    wrote `from .data import save_inputs` still sees the replacement). Returns the original."""
    mod = importlib.import_module(module)
    original = getattr(mod, name)
    mp.setattr(mod, name, replacement)
    for mname, m in list(sys.modules.items()):
        if m is None or not mname.startswith("qlab.stackbot") or m is mod:
            continue
        for attr, val in list(vars(m).items()):
            if val is original:
                mp.setattr(m, attr, replacement)
    return original


# ====================================================================================================== homes
def _reload_config():
    import qlab.config as config
    importlib.reload(config)
    from qlab.data import store
    store.MANIFEST = config.CACHE / "manifest.json"
    return config


class Home:
    """A throwaway project home: QLAB_HOME for the bot, its config and research files, the lab's stored fund files
    (data/cache/daily, decisions item 2) and ^IRX with its manifest entry (spec 7.5 (c)). `bot_root` is
    var/stackbot, the bot's own folder (spec 7.2)."""

    def __init__(self, root: Path, world: "World | None" = None, *, card: bool = True):
        self.root = Path(root)
        assert self.root.resolve() != LIVE.resolve() and LIVE.resolve() not in self.root.resolve().parents
        for sub in ("config", "var", "data/cache/daily", "data/reference", "reports", "research/hypotheses"):
            (self.root / sub).mkdir(parents=True, exist_ok=True)
        if card:
            shutil.copy2(CARD, self.root / CARD_REL)
        self.bot_root = self.root / "var" / "stackbot"
        self.cfg_dir = self.root / "cfgs"
        self.cfg_dir.mkdir(exist_ok=True)
        self.world = world
        self.irx_retrieved: str | None = None       # None: the fund tick refreshed ^IRX at the close plus 10 min

    @contextlib.contextmanager
    def activate(self):
        """QLAB_HOME at this home for the block, qlab.config reloaded; the previous home is restored after."""
        old = os.environ.get("QLAB_HOME")
        os.environ["QLAB_HOME"] = str(self.root)
        config = _reload_config()
        assert Path(config.ROOT).resolve() == self.root.resolve()
        try:
            yield self
        finally:
            if old is None:
                os.environ.pop("QLAB_HOME", None)
            else:
                os.environ["QLAB_HOME"] = old
            _reload_config()

    # ---------------------------------------------------------------------------------------------- config
    @property
    def config_path(self) -> Path:
        return self.root / "config" / "stackbot.yaml"

    def yaml_text(self, **over) -> str:
        """Section 5's file, with the card's sha256 and the code's fingerprint filled in as the builder would."""
        vals = {"enabled": True, "card": "H043", "card_path": CARD_REL, "card_sha256": card_sha(),
                "strategy": "ls_stock_stack", "start": START, "capital": 10000.0, "control_seed": [43, 3],
                "fingerprint": None}
        vals.update(over)
        if vals["fingerprint"] is None:
            vals["fingerprint"] = fingerprint()
        lines = ["# Stack 2's shadow bot: card H043 (made up for a test)"]
        for k, v in vals.items():
            if v is _MISSING:
                continue
            if isinstance(v, bool):
                txt = "true" if v else "false"
            elif isinstance(v, (list, tuple)):
                txt = "[" + ", ".join(str(x) for x in v) + "]"
            elif isinstance(v, float):
                txt = repr(v)
            else:
                txt = str(v)
            lines.append(f"{k}: {txt}")
        return "\n".join(lines) + "\n"

    def write_config(self, **over) -> Path:
        self.config_path.write_text(self.yaml_text(**over))
        return self.config_path

    def cfg(self, **over):
        """A StackConfig loaded with qlab.stackbot.config.load from a file outside config/ (so that whether the
        config is in place stays the test's choice)."""
        text = self.yaml_text(**over)
        path = self.cfg_dir / (hashlib.sha256(text.encode()).hexdigest()[:12] + ".yaml")
        path.write_text(text)
        load = new("qlab.stackbot.config", "load")
        with self.activate():
            cfg = load(path)
        assert cfg is not None, "[adapter] config.load(path) gave None for a file in place"
        return cfg


@lru_cache(maxsize=1)
def card_sha() -> str:
    return hashlib.sha256(CARD.read_bytes()).hexdigest()


@lru_cache(maxsize=1)
def card_params() -> dict:
    from qlab.research import cards
    return cards.parse(CARD).meta["params"]


_FP: dict = {}


def fingerprint() -> str:
    """The code's behaviour fingerprint, as `qlab stackbot seal` prints it (spec 8.5: fingerprint.behaviour_sha)."""
    if "fp" not in _FP:
        sha = new("qlab.stackbot.fingerprint", "behaviour_sha")
        _FP["fp"] = str(sha(copy.deepcopy(card_params())))
    return _FP["fp"]


@contextlib.contextmanager
def fast_fingerprint():
    """The fingerprint is computed once per test session (the code does not change inside it): every binding of
    qlab.stackbot.fingerprint.behaviour_sha returns the cached value for the card's params."""
    if importlib.util.find_spec("qlab.stackbot") is None:
        yield
        return
    try:
        mod = importlib.import_module("qlab.stackbot.fingerprint")
    except Exception:  # noqa: BLE001 - the test itself reports a broken build
        yield
        return
    real = mod.behaviour_sha
    cache: dict = {}

    def cached(params, *a, **k):
        key = json.dumps(params, sort_keys=True, default=str) + repr(a) + repr(sorted(k.items()))
        if key not in cache:
            cache[key] = real(params, *a, **k)
        return cache[key]

    if "fp" in _FP:
        cache[json.dumps(card_params(), sort_keys=True, default=str) + "()" + "[]"] = _FP["fp"]
    with pytest.MonkeyPatch.context() as mp:
        patch_everywhere(mp, "qlab.stackbot.fingerprint", "behaviour_sha", cached)
        yield


# ====================================================================================================== worlds
LSDATA_FIELDS = ("sessions", "keys", "O", "H", "L", "C", "V", "night", "day", "split", "dividend", "spin_value",
                 "has_bar", "U", "rank", "sector", "funds", "rf", "month_ranks")


@dataclass
class World:
    sessions: pd.DatetimeIndex
    keys: list
    O: np.ndarray
    H: np.ndarray
    L: np.ndarray
    C: np.ndarray
    V: np.ndarray
    night: np.ndarray
    day: np.ndarray
    split: np.ndarray
    dividend: np.ndarray
    spin_value: np.ndarray
    has_bar: np.ndarray
    U: np.ndarray
    rank: np.ndarray
    sector: np.ndarray
    funds: dict
    rf: np.ndarray
    month_ranks: dict
    stored_skip: dict = field(default_factory=dict)       # fund -> sessions the lab's stored file lacks
    stored_scale: dict = field(default_factory=dict)      # (fund, session) -> factor on the stored file's prices
    _data: object = field(default=None, repr=False)

    def i(self, s) -> int:
        loc = self.sessions.get_indexer([S(s)])[0]
        if loc < 0:
            raise ValueError(f"{s} is not a session of this world")
        return int(loc)

    def k(self, key: str) -> int:
        return list(self.keys).index(key)

    def copy(self) -> "World":
        out = copy.deepcopy(dataclasses.replace(self, _data=None))
        return out

    def data(self):
        """The builder-independent LSData of this world (qlab.stocks.ls_data.LSData), built once."""
        if self._data is None:
            from qlab.stocks.ls_data import LSData
            kw = {n: copy.deepcopy(getattr(self, n)) for n in LSDATA_FIELDS}
            kw["sessions"] = pd.DatetimeIndex(self.sessions)
            kw["keys"] = list(self.keys)
            self._data = LSData(**kw)
            self._data.validate()
        return self._data


def _names(rng: np.random.Generator, K: int) -> list[str]:
    letters = np.array(list("ABCDEFGHIJKLMNOPQRSTUVWXYZ"))
    out: list[str] = []
    seen: set = set()
    while len(out) < K:
        name = "".join(rng.choice(letters, int(rng.integers(2, 5))))
        if name not in seen and name not in SIGNAL_FUNDS:
            seen.add(name)
            out.append(name)
    return out


def recompute(w: World) -> World:
    """night and day from the prices, as the stock panel defines them (CONVENTIONS-STOCKS 2): night[t] =
    O[t] / ((C[t-1] - dividend[t] - spin_value[t]) / split[t]) - 1, NaN unless both days have a bar; day[t] =
    C[t] / O[t] - 1, NaN without a bar."""
    hb = np.asarray(w.has_bar, bool)
    D, K = w.O.shape
    night = np.full((D, K), np.nan)
    with np.errstate(all="ignore"):
        base = (w.C[:-1] - w.dividend[1:] - w.spin_value[1:]) / w.split[1:]
        night[1:] = np.where(hb[1:] & hb[:-1], w.O[1:] / base - 1.0, np.nan)
        dd = np.where(hb, w.C / w.O - 1.0, np.nan)
    w.night, w.day = night, dd
    w._data = None
    return w


def make_world(seed: int = 7, start: str = WORLD_START, end: str = WORLD_END, K: int = 160, n_list: int = 150,
               nosector: int = 3, pressure: float = 0.45, rf_level: tuple = (0.030, 0.045),
               sectors: tuple | None = None) -> World:
    """A made-up market on the XNYS calendar: SPY, IEF, HYG, GLD, USO, UUP and the nine sector funds with random
    returns and volumes (some sector-fund weeks pressured, for N2); ^IRX between 3% and 4.5% by month; K stocks with
    random betas, sectors, fund exposures, idiosyncratic risk and night/day split; quarterly dividends for about
    four in ten; one 2-for-1 split in 2026-03; monthly top-200 lists of n_list keys from three months before the
    first session to the month after the last (ranks drift, so keys enter and leave); a few keys with no sector.
    Every key has a bar on every session: scenarios remove bars. The key order in the arrays is not alphabetical."""
    rng = np.random.default_rng(seed)
    sess = cal.sessions(start, end)
    D = len(sess)
    names = _names(rng, K)
    mkt = rng.normal(0.0003, 0.009, D)
    mkt[0] = 0.0
    sect = 0.7 * mkt[:, None] + rng.normal(0.0, 0.006, (D, 9))
    other = {f: a * mkt + rng.normal(0.0, s, D) for f, a, s in
             (("IEF", -0.2, 0.004), ("HYG", 0.3, 0.003), ("GLD", 0.05, 0.009), ("USO", 0.5, 0.018),
              ("UUP", -0.1, 0.004))}
    funds = {}
    for f in SIGNAL_FUNDS:
        r = mkt.copy() if f == "SPY" else (sect[:, SECTORS.index(f)].copy() if f in SECTORS else other[f].copy())
        r[0] = 0.0
        funds[f] = {"adj_close": float(rng.uniform(20, 300)) * np.cumprod(1.0 + r),
                    "volume": rng.lognormal(16.0, 0.15, D)}
    mondays = (sess - pd.to_timedelta(sess.weekday, unit="D"))
    for mon in sorted(set(mondays)):
        if rng.random() < pressure:
            sel = np.flatnonzero(mondays == mon)
            for f in rng.choice(SECTORS, int(rng.integers(2, 5)), replace=False):
                funds[f]["volume"][sel] *= float(rng.uniform(1.6, 2.4))
    periods = sess.to_period("M")
    rf_month = {str(m): float(rng.uniform(*rf_level)) for m in pd.period_range(periods[0], periods[-1], freq="M")}
    rf = np.array([rf_month[str(p)] for p in periods])
    beta = rng.uniform(0.3, 1.7, K)
    sec_of = rng.choice(9, K, p=[0.06, 0.08, 0.15, 0.10, 0.20, 0.08, 0.06, 0.15, 0.12])
    if sectors is not None:
        sec_of = np.array([sectors[i % len(sectors)] for i in range(K)])
    no_sec = set(rng.choice(K, nosector, replace=False).tolist()) if nosector else set()
    expo = rng.normal(0.0, 0.25, (K, 5))
    idio = rng.uniform(0.008, 0.02, K)
    nightpart = rng.uniform(0.1, 0.5, K)
    oth = np.column_stack([other[f] for f in ("IEF", "HYG", "GLD", "USO", "UUP")])
    ret = (beta[None, :] * mkt[:, None] + 0.6 * (sect[:, sec_of] - 0.7 * mkt[:, None]) + oth @ expo.T
           + rng.normal(0.0, 1.0, (D, K)) * idio[None, :])
    night_r = nightpart[None, :] * ret + rng.normal(0.0, 0.002, (D, K))
    div_frac = np.zeros((D, K))
    payers = np.flatnonzero(rng.random(K) < 0.4)
    for k in payers.tolist():
        phase, yld = int(rng.integers(0, 3)), float(rng.uniform(0.01, 0.04))
        for m in pd.period_range(periods[0], periods[-1], freq="M"):
            if (m.month - 1) % 3 != phase:
                continue
            cand = np.flatnonzero(periods == m)
            cand = cand[cand > 0]
            if len(cand):
                div_frac[int(rng.choice(cand)), k] = yld / 4.0
    split = np.ones((D, K))
    sk = int(rng.integers(0, K))
    sd = np.flatnonzero(periods == pd.Period("2026-03", freq="M"))
    if len(sd):
        split[int(rng.choice(sd)), sk] = 2.0
        div_frac[:, sk] = 0.0
    O, C = np.empty((D, K)), np.empty((D, K))
    dividend = np.zeros((D, K))
    p0 = rng.uniform(15.0, 400.0, K)
    O[0] = p0
    C[0] = p0 * (1.0 + ret[0] - night_r[0])
    for t in range(1, D):
        dividend[t] = np.round(div_frac[t] * C[t - 1], 4)
        base = (C[t - 1] - dividend[t]) / split[t]
        O[t] = (1.0 + night_r[t]) * base
        C[t] = O[t] * ((1.0 + ret[t]) / (1.0 + night_r[t]))
    H = np.maximum(O, C) * (1.0 + np.abs(rng.normal(0.0, 0.004, (D, K))))
    L = np.minimum(O, C) * (1.0 - np.abs(rng.normal(0.0, 0.004, (D, K))))
    V = rng.lognormal(14.5, 0.8, K)[None, :] * rng.lognormal(0.0, 0.3, (D, K)) * np.cumprod(split, axis=0)
    shock = rng.random((D, K)) < 0.03
    V[shock] *= rng.uniform(2.0, 5.0, int(shock.sum()))
    w = World(sess, names, O, H, L, C, V, np.zeros((D, K)), np.zeros((D, K)), split, dividend, np.zeros((D, K)),
              np.ones((D, K), dtype=bool), np.zeros((D, K), dtype=bool), np.full((D, K), np.nan),
              np.full((D, K), -1, dtype=np.int64), funds, rf, {})
    size = rng.normal(0.0, 1.0, K)
    months = pd.period_range(periods[0] - 3, periods[-1] + 1, freq="M")
    for m in months:
        size = size + rng.normal(0.0, 0.35, K)
        listed = list(np.argsort(-size)[:n_list])
        ranks = np.sort(rng.choice(np.arange(1, 201), len(listed), replace=False))
        w.month_ranks[str(m)] = {names[k]: int(r) for k, r in zip(listed, ranks)}
    for t in range(D):
        lst = w.month_ranks[str(periods[t])]
        for k, name in enumerate(names):
            if name in lst:
                w.U[t, k] = True
                w.rank[t, k] = lst[name]
    for k in range(K):
        w.sector[:, k] = -1 if k in no_sec else int(sec_of[k])
    order = rng.permutation(K)
    w = permute_keys(w, order)
    return recompute(w)


def permute_keys(w: World, order) -> World:
    order = np.asarray(order)
    out = w.copy()
    out.keys = [w.keys[i] for i in order]
    for a in ("O", "H", "L", "C", "V", "night", "day", "split", "dividend", "spin_value", "has_bar", "U", "rank",
              "sector"):
        setattr(out, a, np.asarray(getattr(w, a))[:, order].copy())
    out._data = None
    return out


# ------------------------------------------------------------------------------------------------ scenarios
def remove_bars(w: World, key: str, sessions) -> World:
    """No daily bar for `key` on these sessions (prices NaN, volume 0). Later prices are kept, so the move across the
    gap is the first night after it (the engine's bridged night)."""
    k = w.k(key)
    idx = [w.i(s) for s in sessions]
    w.has_bar[idx, k] = False
    for a in ("O", "H", "L", "C"):
        getattr(w, a)[idx, k] = np.nan
    w.V[idx, k] = 0.0
    return recompute(w)


def crash_then_stop(w: World, key: str, last, fall: float = 0.3) -> World:
    """`key` slides to `fall` of its price over the 20 sessions up to `last` and has no bar after it: a failure of
    R9 (its close at `last` is below half the close 20 sessions earlier)."""
    k = w.k(key)
    L = w.i(last)
    for j, f in enumerate(np.linspace(1.0, fall, 21)):
        for a in ("O", "H", "L", "C"):
            getattr(w, a)[L - 20 + j, k] *= f
    w.dividend[L - 20:, k] = 0.0
    w.split[L - 20:, k] = 1.0
    remove_bars(w, key, w.sessions[L + 1:])
    return recompute(w)


def deep_low(w: World, key: str, s, frac: float = 0.85) -> World:
    """Rule 201 test (A) at the open after s: key's low on s is `frac` of its previous close (on s's share basis)."""
    k, t = w.k(key), w.i(s)
    base = (w.C[t - 1, k] - w.dividend[t, k] - w.spin_value[t, k]) / w.split[t, k]
    w.L[t, k] = min(w.L[t, k], base * frac)
    return w


def gap_down_open(w: World, key: str, s, night: float = -0.12) -> World:
    """Rule 201 test (B) at s: key's night return into s is `night`; its close on s is kept, so every later return,
    and every decision, is unchanged."""
    k, t = w.k(key), w.i(s)
    base = (w.C[t - 1, k] - w.dividend[t, k] - w.spin_value[t, k]) / w.split[t, k]
    w.O[t, k] = base * (1.0 + night)
    w.L[t, k] = min(w.L[t, k], w.O[t, k], w.C[t, k])
    w.H[t, k] = max(w.H[t, k], w.O[t, k], w.C[t, k])
    return recompute(w)


def split_and_dividend(w: World, key: str, s, ratio: float = 2.0, cash: float | None = None) -> World:
    """A `ratio`-for-1 split and a cash dividend (`cash` per pre-split share; 1% of the close by default) on the
    same ex-date s. Every price from s on is divided by the ratio and every volume multiplied by it, so the key's
    total returns are unchanged except for the dividend."""
    k, t = w.k(key), w.i(s)
    cash = round(0.01 * w.C[t - 1, k], 4) if cash is None else float(cash)
    old_base = (w.C[t - 1, k] - w.dividend[t, k]) / w.split[t, k]
    new_base = (w.C[t - 1, k] - cash) / ratio
    scale = new_base / old_base
    for a in ("O", "H", "L", "C"):
        getattr(w, a)[t:, k] *= scale
    w.dividend[t + 1:, k] *= scale
    w.V[t:, k] *= ratio
    w.dividend[t, k] = cash
    w.split[t, k] = ratio
    return recompute(w)


def fund_gap(w: World, fund: str, s) -> World:
    """The feed's series of `fund` has no bar on s (NaN)."""
    w.funds[fund]["adj_close"][w.i(s)] = np.nan
    w.funds[fund]["volume"][w.i(s)] = np.nan
    w._data = None
    return w


# ------------------------------------------------------------------------------------------------ the lab's files
def write_stored_files(home: Home, w: World, *, until=None, irx_retrieved: str | None = None) -> None:
    """The lab's stored Yahoo files in the home (data/cache/daily/<SYMBOL>.csv.gz, the format qlab.data.store
    reads) for the 15 signal funds, from the world's series up to `until` (as the fund tick leaves them after the
    close; minus w.stored_skip, times w.stored_scale), and ^IRX (close = 100 x rf) with its manifest entry retrieved
    at `irx_retrieved` (default: 10 minutes after the close of `until`, the fund tick's POST_CLOSE refresh)."""
    if irx_retrieved is None:
        irx_retrieved = utc_iso(cal.session_close(S(until)) + pd.Timedelta(minutes=10)) if until is not None \
            else FAR_FUTURE
    folder = home.root / "data" / "cache" / "daily"
    folder.mkdir(parents=True, exist_ok=True)
    manifest = {}
    for f in SIGNAL_FUNDS:
        p = np.asarray(w.funds[f]["adj_close"], dtype=float).copy()
        v = np.asarray(w.funds[f]["volume"], dtype=float).copy()
        df = pd.DataFrame({"open": p, "high": p, "low": p, "close": p, "adj_close": p, "volume": v,
                           "dividend": 0.0, "split": 0.0}, index=pd.DatetimeIndex(w.sessions, name="date"))
        for (fund, s), factor in w.stored_scale.items():
            if fund == f and S(s) in df.index:
                df.loc[S(s), ["open", "high", "low", "close", "adj_close"]] *= factor
        skip = [S(s) for s in w.stored_skip.get(f, ())]
        df = df.drop(index=[s for s in skip if s in df.index])
        if until is not None:
            df = df[df.index <= S(until)]
        df = df[np.isfinite(df["adj_close"].to_numpy())]
        df.to_csv(folder / f"{f}.csv.gz", compression="gzip", float_format="%.10f")
        manifest[f] = {"source": "yahoo/yfinance", "retrieved_at": irx_retrieved, "rows": int(len(df)),
                       "first": day(df.index[0]), "last": day(df.index[-1]), "sha256": "made-up",
                       "path": f"data/cache/daily/{f}.csv.gz"}
    irx = pd.DataFrame({"open": 100 * w.rf, "high": 100 * w.rf, "low": 100 * w.rf, "close": 100 * w.rf,
                        "adj_close": 100 * w.rf, "volume": 0.0, "dividend": 0.0, "split": 0.0},
                       index=pd.DatetimeIndex(w.sessions, name="date"))
    if until is not None:
        irx = irx[irx.index <= S(until)]
    irx.to_csv(folder / "_IRX.csv.gz", compression="gzip", float_format="%.8f")
    manifest["^IRX"] = {"source": "yahoo/yfinance", "retrieved_at": irx_retrieved, "rows": int(len(irx)),
                        "first": day(irx.index[0]), "last": day(irx.index[-1]), "sha256": "made-up",
                        "path": "data/cache/daily/_IRX.csv.gz"}
    (home.root / "data" / "cache" / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True))


def write_alpaca_fund_files(root, w: World, *, until, skip=None) -> None:
    """The bot's own daily bars of USO and UUP (var/stackbot/funds/<SYM>.csv.gz) from the world's series up to
    `until`, without the sessions in skip[sym]. Adapter: the layout the build writes and reads (data.funds_path,
    read_alpaca_fund: t, o, h, l, c, v, c_split, v_split, c_all, v_all; t is Alpaca's bar time, UTC)."""
    funds_path = new("qlab.stackbot.data", "funds_path")
    idx = pd.DatetimeIndex(w.sessions)
    for f in ALPACA_FUNDS:
        p = np.asarray(w.funds[f]["adj_close"], dtype=float)
        v = np.asarray(w.funds[f]["volume"], dtype=float)
        keep = (idx <= S(until)) & np.isfinite(p)
        for s in (skip or {}).get(f, ()):
            keep &= idx != S(s)
        t = [f"{pd.Timestamp(s).tz_localize(NY).tz_convert('UTC'):%Y-%m-%dT%H:%M:%SZ}" for s in idx[keep]]
        df = pd.DataFrame({"t": t, "o": p[keep], "h": p[keep], "l": p[keep], "c": p[keep], "v": v[keep],
                           "c_split": p[keep], "v_split": v[keep], "c_all": p[keep], "v_all": v[keep]})
        path = Path(funds_path(Path(root), f))
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path, index=False, compression="gzip", float_format="%.10f")


def set_irx_retrieved(home: Home, when: str) -> None:
    path = home.root / "data" / "cache" / "manifest.json"
    m = json.loads(path.read_text())
    m["^IRX"]["retrieved_at"] = when
    path.write_text(json.dumps(m, indent=1, sort_keys=True))


def utc_iso(ts) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").isoformat(timespec="seconds")


# ====================================================================================================== the ledger
def _norm(s) -> str:
    return re.sub(r"[^a-z0-9]", "", str(s).lower())


def col(row: dict, *names, default=_MISSING):
    """The first of `names` that the row has, compared without case or punctuation (section 12 describes the
    columns in words; these are the likely spellings)."""
    idx = {_norm(k): k for k in row}
    for n in names:
        k = idx.get(_norm(n))
        if k is not None:
            return row[k]
    if default is not _MISSING:
        return default
    raise AssertionError(f"[adapter] none of the columns {names} in {sorted(row)}")


def num(row: dict, *names, default=_MISSING) -> float:
    v = col(row, *names, default=default)
    return float("nan") if v is None else float(v)


def book_of(v) -> str:
    t = _norm(v)
    if t in ("stack", "book", "card", "real", "h043", "s"):
        return "stack"
    if t in ("control", "twin", "coinflip", "c"):
        return "control"
    raise AssertionError(f"[adapter] the book {v!r} is neither the stack nor the control (spec 12: stack, control)")


def side_of(v) -> str:
    raw = str(v).strip().lower()
    if raw in ("-1", "-1.0", "short", "s", "sell"):
        return "short"
    if raw in ("1", "1.0", "+1", "long", "l", "buy"):
        return "long"
    raise AssertionError(f"[adapter] the side {v!r} is neither long nor short")


def as_list(v) -> list:
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    if isinstance(v, str):
        try:
            got = json.loads(v)
            return [str(x) for x in got] if isinstance(got, list) else [str(got)]
        except ValueError:
            return [x.strip() for x in v.split(",") if x.strip()]
    return [str(v)]


class LedgerView:
    """var/stackbot/state.db read-only, table by table (spec section 12: the table names are the spec's)."""

    def __init__(self, root):
        self.path = Path(root) / "state.db"
        assert self.path.exists(), f"no ledger at {self.path}"

    def _con(self):
        con = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True, timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def tables(self) -> set:
        con = self._con()
        try:
            return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        finally:
            con.close()

    def rows(self, table: str) -> list[dict]:
        con = self._con()
        try:
            names = {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if table not in names:
                raise AssertionError(f"[adapter] the ledger has no table {table!r} (spec 12); it has {sorted(names)}")
            return [dict(r) for r in con.execute(f"SELECT * FROM {table}")]
        finally:
            con.close()

    def dump(self, skip_tables=("runs",), skip_cols=None, root=None) -> dict:
        """Every table's rows, sorted, without the runs table and columns that hold wall-clock times or process ids
        (the reading of D9 in tests/STACKBOT_TEST_NOTES.md)."""
        skip_cols = skip_cols or (lambda c: _norm(c) in ("at", "pid", "started", "finished", "madeat", "bookedat",
                                                          "decidedat", "createdat", "downloadedat", "lastattempt",
                                                          "found_at", "foundat", "updatedat", "checkedat", "time",
                                                          "sha256", "sha", "inputssha", "dayfilesha", "bytes"))
        out = {}
        for t in sorted(self.tables()):
            if t in skip_tables or t.startswith("sqlite_"):
                continue
            rows = [{k: v for k, v in r.items() if not skip_cols(k)} for r in self.rows(t)]
            if t == "meta":
                rows = [r for r in rows if not re.search(r"created|_at$|time|^at$", str(col(r, "key", default="")))]
            texts = []
            real = pd.Timestamp.now(tz="UTC")
            wall = {f"{real + pd.Timedelta(days=k):%Y-%m-%d}" for k in (-1, 0, 1)}
            for r in rows:
                s = json.dumps(r, sort_keys=True, default=str)
                if root is not None:
                    for prefix in {str(Path(root)), str(Path(root).resolve())}:
                        s = s.replace(prefix, "<ROOT>")
                s = re.sub(r"(20\d\d-\d\d-\d\d)[T ]\d\d:\d\d:\d\d(\.\d+)?([+-]\d\d:\d\d|Z)?",
                           lambda m: "<WALL>" if m.group(1) in wall else m.group(0), s)
                texts.append(s)
            out[t] = sorted(texts)
        return out


def _by(rows, book):
    return [r for r in rows if book is None or book_of(col(r, "book")) == book]


def marks(lv: LedgerView, book="stack") -> dict:
    return {day(col(r, "session")): r for r in _by(lv.rows("marks"), book)}


HELD_NIGHT = ("night_weight", "night", "night_w", "h_night", "held_night", "hn", "night_weights", "w_night")
HELD_DAY = ("day_weight", "day", "day_w", "h_day", "held_day", "hd", "day_weights", "w_day")


def held(lv: LedgerView, book="stack") -> dict:
    out: dict = {}
    for r in _by(lv.rows("held"), book):
        out.setdefault(day(col(r, "session")), {})[str(col(r, "key"))] = (num(r, *HELD_NIGHT), num(r, *HELD_DAY))
    return out


def per_session(lv: LedgerView, table: str, book="stack") -> dict:
    out: dict = {}
    for r in _by(lv.rows(table), book):
        out.setdefault(day(col(r, "session")), {})[str(col(r, "key"))] = r
    return out


def sessions(lv: LedgerView) -> dict:
    return {day(col(r, "session")): r for r in lv.rows("sessions")}


def decide_status(row) -> str:
    return str(col(row, "decide_status", "decide", "decision_status", "decision", "decided")).upper()


def book_status(row) -> str:
    return str(col(row, "book_status", "booked_status", "booking", "booking_status")).upper()


def clean_of(row):
    v = col(row, "clean")
    return None if v is None else bool(int(v))


def decisions(lv: LedgerView, book="stack") -> list[dict]:
    """The ledger's decisions of a book with their legs (tables decisions and legs)."""
    legs_by: dict = {}
    for r in lv.rows("legs"):
        legs_by.setdefault(col(r, "decision", "decision_id", "dec", "dec_id", "id_decision"), []).append(r)
    out = []
    for r in _by(lv.rows("decisions"), book):
        legs = legs_by.get(col(r, "id"), [])
        lg = sorted(str(col(x, "key")) for x in legs if side_of(col(x, "side")) == "long")
        sh = sorted(str(col(x, "key")) for x in legs if side_of(col(x, "side")) == "short")
        out.append({"sleeve": str(col(r, "sleeve")), "decide": day(col(r, "decide")),
                    "trade": day(col(r, "trade")), "cash": bool(int(col(r, "cash"))),
                    "choice": sorted(as_list(col(r, "choice"))), "long": lg, "short": sh,
                    "first_run": col(r, "first_run", default=None), "row": r, "legs": legs})
    return sorted(out, key=lambda d: (d["decide"], SLEEVES.index(d["sleeve"])))


def checks(lv: LedgerView, kind=None) -> list[dict]:
    rows = lv.rows("checks")
    return [r for r in rows if kind is None or _norm(col(r, "kind")) == _norm(kind)]


def result_of(row) -> str:
    return _norm(col(row, "result"))


def incidents(lv: LedgerView) -> list[dict]:
    return lv.rows("incidents")


def meta(lv: LedgerView) -> dict:
    return {str(col(r, "key")): col(r, "value") for r in lv.rows("meta")}


def text_of(rows) -> str:
    return json.dumps(rows, default=str)


# ====================================================================================================== the bot
def made_up_costs(w: World, seed: int = 3, share: float = 0.5):
    """LSCosts on a made-up half-spread table (the file's layout {key: {"open": {year: bp}, "rest": {year: bp}}}):
    about half the keys have rest values for 2025 and 2026, the others none (the half-cent fallback)."""
    from qlab.stocks.ls_engine import LSCosts
    rng = np.random.default_rng(seed)
    table = {}
    for key in w.keys:
        if rng.random() < share:
            years = {str(y): round(float(rng.uniform(0.2, 1.2)), 2) for y in (2025, 2026)}
            table[key] = {"open": dict(years), "rest": dict(years)}
    return LSCosts(half_spread_table=table)


def make_bot(cfg, root, world, *, costs=None, readonly=False, positions_only=False, provider_kw=None):
    """StackBot(cfg, root, SyntheticProvider(full, ...), costs=..., readonly=..., positions_only=...) (spec section 4).
    `provider_kw`: the build's SyntheticProvider hooks for what the synthetic path cannot read from files (adapter, see
    `provider_hooks`); a keyword the provider does not take is left out."""
    StackBot = new("qlab.stackbot.bot", "StackBot")
    Provider = new("qlab.stackbot.data", "SyntheticProvider")
    full = world.data() if isinstance(world, World) else world
    kw = dict(provider_kw or {})
    accepted = set(inspect.signature(Provider).parameters)
    kw = {k: v for k, v in kw.items() if k in accepted}
    return StackBot(cfg, Path(root), Provider(full, **kw), costs=costs, readonly=readonly,
                    positions_only=positions_only)


def vendor_frames(files: World, feed: World, until=None):
    """The vendor check's two sides for the build's SyntheticProvider(frames=(alpaca, yahoo)), through `until`:
    Alpaca's USO and UUP (c_split, c_all) from the feed's world, the stored Yahoo files' (close, adj_close) from the
    files' world, with its stored_scale and stored_skip applied (as write_stored_files writes them)."""
    alpaca, yahoo = {}, {}
    idx = pd.DatetimeIndex(feed.sessions)
    for f in ALPACA_FUNDS:
        a = np.asarray(feed.funds[f]["adj_close"], dtype=float)
        df = pd.DataFrame({"c_split": a, "c_all": a, "v_all": np.asarray(feed.funds[f]["volume"], dtype=float)},
                          index=idx)
        alpaca[f] = df[np.isfinite(df["c_all"].to_numpy())]
        p = np.asarray(files.funds[f]["adj_close"], dtype=float).copy()
        y = pd.DataFrame({"close": p, "adj_close": p.copy()}, index=pd.DatetimeIndex(files.sessions))
        for (fund, s), factor in files.stored_scale.items():
            if fund == f and S(s) in y.index:
                y.loc[S(s), ["close", "adj_close"]] *= factor
        skip = [S(s) for s in files.stored_skip.get(f, ())]
        y = y.drop(index=[s for s in skip if s in y.index])
        yahoo[f] = y[np.isfinite(y["adj_close"].to_numpy())]
        if until is not None:
            alpaca[f] = alpaca[f][alpaca[f].index <= S(until)]
            yahoo[f] = yahoo[f][yahoo[f].index <= S(until)]
    return alpaca, yahoo


def served_world(feed: World, files: World) -> World:
    """The one world the build's SyntheticProvider serves (its synthetic path reads no stored file): the feed's
    stocks, USO and UUP (Alpaca's), and for the 13 other signal funds the lab's stored files as the files' world holds
    them (decisions item 2): its stored_scale on their prices and no value on its stored_skip sessions. The feed itself
    when the files' world holds the feed's series of those 13."""
    touched = any(f in STORED_FUNDS and files.stored_skip.get(f) for f in files.stored_skip) or \
        any(f in STORED_FUNDS for f, _ in files.stored_scale)
    if not touched and (files is feed or all(
            np.array_equal(np.asarray(files.funds[f][n], dtype=float), np.asarray(feed.funds[f][n], dtype=float),
                           equal_nan=True) for f in STORED_FUNDS for n in ("adj_close", "volume"))):
        return feed
    out = dataclasses.replace(feed, funds=dict(feed.funds), _data=None)
    for f in STORED_FUNDS:
        a = np.asarray(files.funds[f]["adj_close"], dtype=float).copy()
        v = np.asarray(files.funds[f]["volume"], dtype=float).copy()
        for (g, s), factor in files.stored_scale.items():
            if g == f:
                a[files.i(s)] *= factor
        for s in files.stored_skip.get(f, ()):
            a[files.i(s)] = np.nan
            v[files.i(s)] = np.nan
        out.funds[f] = {"adj_close": a, "volume": v}
    return out


def provider_hooks(home: "Home", files: World, feed: World, until=None) -> dict:
    """What the build's synthetic path takes from its SyntheticProvider instead of the lab's files (it reads the stored
    fund files, ^IRX's manifest and its own Alpaca fund files only on the live path, data.AlpacaProvider): ^IRX's
    retrieval time (irx_retrieved, when the test set one) and the vendor check's frames."""
    kw: dict = {"frames": vendor_frames(files, feed, until)}
    if home.irx_retrieved is not None:
        kw["irx_retrieved"] = pd.Timestamp(home.irx_retrieved)
    return kw


def call_dollars(session, **over):
    """book.dollars(...) (10.2) for one session of an empty book (adapter: the spec names dollars(...) without its
    arguments; the build's are (session, e_prev, held_night, held_day, night_ret, day_ret, rfn, cdays, rate_bps, *,
    ...)). An argument without a default that this table cannot fill is an adapter failure."""
    dollars = new("qlab.stackbot.book", "dollars")
    values = {"session": S(session), "s": S(session), "e_prev": 10000.0, "held_night": {}, "held_day": {},
              "night_ret": {}, "day_ret": {}, "rfn": 0.0, "cdays": 1.0, "rate_bps": {}, **over}
    kw = {}
    for name, prm in inspect.signature(dollars).parameters.items():
        if name in values:
            kw[name] = values[name]
        elif prm.default is inspect.Parameter.empty and prm.kind not in (prm.VAR_POSITIONAL, prm.VAR_KEYWORD):
            raise AssertionError(f"[adapter] book.dollars has an argument {name!r} the test cannot fill")
    return dollars(**kw)


def bot_status(cfg, root, now):
    """The build's status: qlab.stackbot.bot.status(now=..., root=..., cfg=...), the dict messages.line reads."""
    status = new("qlab.stackbot.bot", "status")
    return status(now=now, root=Path(root), cfg=cfg)


def run_at(bot, now) -> dict:
    """Run whatever is due at `now` (New York). The spec does not name the method (section 4 lists StackBot only);
    the lab's other bots call it run_due(now)."""
    for name in ("run_due", "run", "tick", "run_once"):
        fn = getattr(bot, name, None)
        if callable(fn):
            return fn(now)
    raise AssertionError("[adapter] StackBot has none of run_due, run, tick, run_once")


def close(bot) -> None:
    fn = getattr(bot, "close", None)
    if callable(fn):
        fn()


class Sim:
    """A home, a world and a config: the stack bot run at chosen New York times, each run by a new StackBot (as each
    run is a new process), always inside the home and the guards."""

    def __init__(self, home: Home, world: World, cfg=None, costs=None):
        self.home, self.world = home, world
        self.cfg = cfg if cfg is not None else home.cfg()
        self.costs = costs if costs is not None else made_up_costs(world)
        self.results: list = []

    def refresh(self, now, files: World | None = None) -> None:
        """What the fund tick has done by `now`: the stored fund files and ^IRX end at the latest due session."""
        write_stored_files(self.home, files or self.world, until=latest_due(now),
                           irx_retrieved=self.home.irx_retrieved)

    def run(self, now, world: World | None = None, cfg=None, files: World | None = None,
            refresh: bool = True) -> dict:
        """One run at `now`: `world` is the feed (the SyntheticProvider's data), `files` the world the lab's stored
        files come from (default: the Sim's world)."""
        if refresh:
            self.refresh(now, files)
        feed = world or self.world
        stored = files or self.world
        hooks = provider_hooks(self.home, stored, feed, latest_due(now))
        with self.home.activate(), fast_fingerprint():
            bot = make_bot(cfg if cfg is not None else self.cfg, self.home.bot_root, served_world(feed, stored),
                           costs=self.costs, provider_kw=hooks)
            try:
                res = run_at(bot, now)
            finally:
                close(bot)
        self.results.append((now, res))
        return res

    def session(self, s, minute: int = 1, world: World | None = None, cfg=None, files: World | None = None) -> dict:
        return self.run(run_time(s) + pd.Timedelta(minutes=minute), world, cfg, files)

    def through(self, first, last, minute: int = 1, world: World | None = None, skip=(), cfg=None) -> None:
        skip = {day(x) for x in skip}
        for s in cal.sessions(S(first), S(last)):
            if day(s) not in skip:
                self.session(s, minute, world, cfg)

    def status(self, now):
        with self.home.activate(), fast_fingerprint():
            return bot_status(self.cfg, self.home.bot_root, now)

    def line(self, now, world: World | None = None) -> str:
        line = new("qlab.stackbot.messages", "line")
        st = self.status(now)
        with self.home.activate():
            out = line(st, now)
        assert isinstance(out, str) and "\n" not in out.strip(), f"the line is not one line: {out!r}"
        return out.strip()

    def ledger(self) -> LedgerView:
        return LedgerView(self.home.bot_root)

    def snapshot(self, dest: Path) -> Path:
        dest = Path(dest)
        if dest.exists():
            shutil.rmtree(dest)
        shutil.copytree(self.home.bot_root, dest)
        return dest

    def restore(self, src: Path) -> None:
        if self.home.bot_root.exists():
            shutil.rmtree(self.home.bot_root)
        shutil.copytree(src, self.home.bot_root)


def cli(home: Home, *argv, capsys=None) -> tuple[int, str, str]:
    """`qlab <argv>` in the home (qlab.cli.main), with its output."""
    from qlab import cli as cli_mod
    with home.activate(), fast_fingerprint():
        importlib.reload(cli_mod)
        try:
            code = cli_mod.main(list(argv))
        except SystemExit as exc:
            code = exc.code if isinstance(exc.code, int) else 1
    out, err = capsys.readouterr() if capsys is not None else ("", "")
    return int(code or 0), out, err


def files_sha(root: Path) -> dict:
    out = {}
    for p in sorted(Path(root).rglob("*")):
        if p.is_file():
            out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


@contextlib.contextmanager
def sim_time(now):
    """The wall clock reads a simulated New York moment (for the lock's start time, last_start.json and a run that
    died): time.time() and pandas.Timestamp.now(), advancing with the real clock from `now`."""
    with pytest.MonkeyPatch.context() as mp:
        t0 = pd.Timestamp(now).timestamp()
        real = time.monotonic
        m0 = real()
        fake = lambda: t0 + (real() - m0)            # noqa: E731
        mp.setattr(time, "time", fake)

        def ts_now(cls, tz=None):
            utc = pd.Timestamp(fake(), unit="s", tz="UTC")
            return utc.tz_convert(tz) if tz is not None else utc.tz_convert(NY).tz_localize(None)
        mp.setattr(pd.Timestamp, "now", classmethod(ts_now))
        yield


# ====================================================================================================== the oracle
@dataclass(frozen=True)
class ODec:
    """A decision by names and dates: what the ledger records (spec 8.2)."""
    sleeve: str
    decide: str
    trade: str
    choice: tuple
    long: tuple
    short: tuple
    cash: bool


def stack():
    from qlab.strategies.stack2 import LSStockStack
    return LSStockStack(**copy.deepcopy(card_params()))


def last_me(s) -> pd.Timestamp:
    for x in reversed(cal.sessions(S(s) - pd.Timedelta(days=45), S(s))):
        if is_me(x):
            return pd.Timestamp(x)
    raise AssertionError(s)


def last_we(s) -> pd.Timestamp:
    for x in reversed(cal.sessions(S(s) - pd.Timedelta(days=14), S(s))):
        if is_we(x):
            return pd.Timestamp(x)
    raise AssertionError(s)


def real_decisions(w: World, first, last, missed=(), st=None) -> dict:
    """The stack's decisions from those in force at the first run (spec 6.5: the latest month-end at or before
    `first` for the monthly sleeves, the latest week-end for N2) through those made at `last`, by names; `missed`
    holds decision dates (or (sleeve, date) pairs) that were SKIPPED or FAILED: they are left out, so the previous
    decision carries (spec 8.4)."""
    data = w.data()
    st = st or stack()
    keys = list(data.keys)
    missed = {(m if isinstance(m, tuple) else (None, day(m))) for m in missed}
    out = {}
    for s, decs in st.all_decisions(data).items():
        lo = last_we(first) if s == "N2" else last_me(first)
        rows = []
        for d in decs:
            dd = pd.Timestamp(data.sessions[d.decide])
            if dd < lo or dd > S(last):
                continue
            if (None, day(dd)) in missed or (s, day(dd)) in missed:
                continue
            rows.append(ODec(s, day(dd), day(data.sessions[d.trade]), tuple(sorted(keys[i] for i in d.choice)),
                             tuple(sorted(keys[i] for i in d.long)), tuple(sorted(keys[i] for i in d.short)),
                             bool(d.cash)))
        out[s] = rows
    return out


def to_research(decs: dict, data) -> dict:
    """ODec lists as the research Decision objects held_weights takes, with `until` the next made decision's trade
    (spec 8.4), on the data's indices."""
    from qlab.strategies.stack2 import Decision
    idx = {str(k): i for i, k in enumerate(data.keys)}
    pos = lambda x: int(data.sessions.get_loc(S(x)))      # noqa: E731
    out = {}
    for s, rows in decs.items():
        res = []
        for j, d in enumerate(rows):
            until = pos(rows[j + 1].trade) if j + 1 < len(rows) else data.D
            arr = lambda names: np.array(sorted(idx[k] for k in names), dtype=np.int64)   # noqa: E731
            res.append(Decision(s, pos(d.decide), pos(d.trade), until, arr(d.choice), arr(d.long), arr(d.short),
                                bool(d.cash)))
        out[s] = res
    return out


def reference_draw(real: dict, seed=(43, 3)) -> tuple[dict, list, int]:
    """The control's live draw, written from spec 9.2 and 9.3 and the lead's decision 3. One generator
    numpy.random.default_rng([43, 3]) for the bot's life. At each decision day, oldest first: each sleeve's legs
    against its previous made decision give continuing, ended and new spells (a key moving from long to short ends one
    and starts another; a cash decision ends them all). Ended spells release their control key. New spells are drawn
    by decision date, then sleeve in R6 order, then side (long before short), then the real key alphabetically; each
    takes eligible[rng.integers(len(eligible))] with eligible = the sleeve's choice set at the start, sorted by key,
    minus every key the control's same sleeve holds, on either side, at its previous decision or now (continuing
    spells and spells already drawn); with none eligible the spell is dropped for its life. The control's decision
    has the real one's dates, choice set and cash flag, and the control keys of its active spells."""
    rng = np.random.default_rng(list(seed))
    dates = sorted({d.decide for rows in real.values() for d in rows})
    by = {s: {d.decide: d for d in rows} for s, rows in real.items()}
    prev_real = {s: None for s in SLEEVES}
    prev_ctrl = {s: set() for s in SLEEVES}
    active = {s: {"long": {}, "short": {}} for s in SLEEVES}
    out = {s: [] for s in real}
    spells, open_sp = [], {}
    dropped = 0
    for date in dates:
        deciding = [s for s in SLEEVES if s in by and date in by[s]]
        new = []
        for s in deciding:
            dec, p = by[s][date], prev_real[s]
            for side in ("long", "short"):
                now_leg = set() if dec.cash else set(getattr(dec, side))
                old_leg = set() if (p is None or p.cash) else set(getattr(p, side))
                for rk in sorted(old_leg - now_leg):
                    active[s][side].pop(rk, None)
                    sp = open_sp.pop((s, side, rk))
                    sp["end"] = date
                for rk in now_leg - old_leg:
                    new.append((date, SLEEVES.index(s), 0 if side == "long" else 1, rk, s, side))
        new.sort(key=lambda x: x[:4])
        for _, _, _, rk, s, side in new:
            dec = by[s][date]
            now_held = {v for sd in ("long", "short") for v in active[s][sd].values() if v is not None}
            eligible = sorted(set(dec.choice) - prev_ctrl[s] - now_held)
            ck = eligible[int(rng.integers(len(eligible)))] if eligible else None
            dropped += ck is None
            active[s][side][rk] = ck
            sp = {"sleeve": s, "side": side, "real": rk, "control": ck, "start": date, "end": None,
                  "eligible": len(eligible)}
            spells.append(sp)
            open_sp[(s, side, rk)] = sp
        for s in deciding:
            dec = by[s][date]
            lg = tuple(sorted(v for v in active[s]["long"].values() if v is not None))
            sh = tuple(sorted(v for v in active[s]["short"].values() if v is not None))
            if dec.cash:
                lg, sh = (), ()
            out[s].append(ODec(s, date, dec.trade, dec.choice, lg, sh, dec.cash))
            prev_ctrl[s] = set(lg) | set(sh)
            prev_real[s] = dec
    reference_draw.last_state = json.loads(json.dumps(rng.bit_generator.state))
    return out, spells, dropped


def kind_of(a: float, b: float) -> str:
    """Spec 10.3's kinds: buy, sell, short, cover, or flip when the sign changes."""
    if a >= 0 and b >= 0:
        return "buy" if b > a else "sell"
    if a <= 0 and b <= 0:
        return "short" if b < a else "cover"
    return "flip"


@dataclass
class BookPath:
    decisions: dict
    night: np.ndarray
    dayw: np.ndarray
    res: object
    comp: object
    sessions: pd.DatetimeIndex
    e_open: np.ndarray
    e_close: np.ndarray
    targets: np.ndarray


class Oracle:
    """The two books as the research code books them (spec 10.4): held_weights from the first trade with the
    decisions in force, run_ls's components, and the dollar chain of 10.2 (no night on the first trade session)."""

    def __init__(self, w: World, first, last, costs, missed=()):
        self.w, self.data, self.costs = w, w.data(), costs
        self.first, self.last = S(first), S(last)
        self.st = stack()
        self.real = real_decisions(w, first, last, missed, self.st)
        self.control, self.spells, self.dropped = reference_draw(self.real)
        self.rng_state = reference_draw.last_state
        self.s0 = int(self.data.sessions.get_loc(nxt(first)))
        self.end = int(self.data.sessions.get_loc(self.last))
        self.first_trade = day(self.data.sessions[self.s0])
        self.books = {"stack": self._path(self.real), "control": self._path(self.control)}

    def _path(self, decs) -> BookPath:
        from qlab.stocks.ls_engine import run_ls
        rd = to_research(decs, self.data)
        night, dayw = self.st.held_weights(self.data, rd, start=self.s0)
        _, tq = self.st.targets(self.data, rd)
        res = comp = None
        e_open = e_close = np.zeros(0)
        days = pd.DatetimeIndex([])
        if self.end >= self.s0:
            res = run_ls(night, dayw, self.data, self.costs, start=self.s0, end=self.end)
            comp = res.components
            days = pd.DatetimeIndex(res.days)
            e_open, e_close = np.zeros(len(days)), np.zeros(len(days))
            prev = CAPITAL
            for i in range(len(days)):
                eo = CAPITAL if i == 0 else prev * (1.0 + comp.night_net[i] + comp.rf_night[i])
                ec = eo * (1.0 + comp.day_net[i])
                e_open[i], e_close[i] = eo, ec
                prev = ec
        return BookPath(rd, night, dayw, res, comp, days, e_open, e_close, tq)

    # ------------------------------------------------------------------------------------------ by session
    def i(self, s) -> int:
        return int(self.data.sessions.get_loc(S(s)))

    def j(self, book, s) -> int:
        return int(self.books[book].sessions.get_loc(S(s)))

    def H(self, book, s) -> dict:
        row = self.books[book].dayw[self.i(s)]
        return {str(self.data.keys[k]): float(row[k]) for k in np.flatnonzero(np.abs(row) > TOL)}

    def Hn(self, book, s) -> dict:
        row = self.books[book].night[self.i(s)]
        return {str(self.data.keys[k]): float(row[k]) for k in np.flatnonzero(np.abs(row) > TOL)}

    def T(self, book, s) -> dict:
        row = self.books[book].targets[self.i(s)]
        return {str(self.data.keys[k]): float(row[k]) for k in np.flatnonzero(np.abs(row) > TOL)}

    def E(self, book, s) -> tuple[float, float]:
        b, j = self.books[book], self.j(book, s)
        return float(b.e_open[j]), float(b.e_close[j])

    def e_close_before(self, book, s) -> float:
        j = self.j(book, s)
        return CAPITAL if j == 0 else float(self.books[book].e_close[j - 1])

    def frac(self, book, s, name) -> float:
        return float(getattr(self.books[book].comp, name)[self.j(book, s)])

    def daily_net(self, book) -> pd.Series:
        b = self.books[book]
        return pd.Series(b.comp.daily_net, index=b.sessions)

    def fills(self, book, s) -> dict:
        """Spec 10.3: every key whose day weight differs from its night weight at s."""
        i = self.i(s)
        b = self.books[book]
        rates = self.costs.rates(self.data)[0]
        e_open, _ = self.E(book, s)
        out = {}
        for k in np.flatnonzero(np.abs(b.dayw[i] - b.night[i]) > TOL):
            a, z = float(b.night[i, k]), float(b.dayw[i, k])
            value = abs(z - a) * e_open
            o = float(self.data.O[i, k])
            out[str(self.data.keys[k])] = {"from": a, "to": z, "kind": kind_of(a, z), "open": o, "value": value,
                                           "shares": value / o, "rate_bps": float(rates[i, k]) * 1e4,
                                           "cost": value * float(rates[i, k])}
        return out

    def queue_changes(self, book, s) -> dict:
        """The queue at s: the target in force at s+1 against H(s) (spec 10.3), keys whose change reaches the band."""
        T = self.books[book].targets[self.i(s) + 1]
        H = self.books[book].dayw[self.i(s)]
        return {str(self.data.keys[k]): (float(H[k]), float(T[k]))
                for k in np.flatnonzero(np.abs(T - H) >= BAND - 1e-12)}

    # ------------------------------------------------------------------------------------------ the line
    def holds(self, book, s) -> str:
        return holds_text(self.books[book].dayw[self.i(s)])

    def queue_holds_banded(self, book, t) -> str:
        """HOLDS of the queue on the first run's evening: what the open of t+1 buys from nothing, the targets in force
        (A4, LSStockStack.targets) with |T| at least the band. The lead's ruling of 2026-12-12: the queue holds the
        changes at or above the band, and the line counts what the next open actually buys; netting residuals under
        the band are never traded (tests/STACKBOT_TEST_NOTES.md)."""
        T = self.books[book].targets[self.i(t) + 1].copy()
        T[np.abs(T) < BAND - 1e-12] = 0.0
        return holds_text(T)

    def today(self, book, s) -> float:
        return self.E(book, s)[1] / self.e_close_before(book, s) - 1.0

    def total(self, book, s) -> float:
        return self.E(book, s)[1] / CAPITAL - 1.0

    def total_text(self, s) -> str:
        return (f"since start {pct(self.total('stack', s), 1)} vs control {pct(self.total('control', s), 1)} "
                f"(since {self.first_trade})")

    def rebalances(self, s) -> bool:
        """`rebalances at the open of <d+1>` on a decision day whose queue changes a weight. The queue holds the
        changes of at least the band (the lead's ruling of 2026-12-12; the spec's 2026-12-31 example, a month-end
        without a decision, agrees), so a decision day whose only differences between target and held weight are
        netting residuals under the band has an empty queue and does not rebalance."""
        if not sleeves_of(s):
            return False
        i = self.i(s)
        diff = np.abs(self.books["stack"].targets[i + 1] - self.books["stack"].dayw[i])
        return bool((diff >= BAND - 1e-12).any())

    def residual_only(self, s) -> bool:
        """A decision day whose targets differ from the held weights only by netting residuals under the band: its
        queue is empty, so its line has no rebalance clause."""
        if not sleeves_of(s):
            return False
        i = self.i(s)
        diff = np.abs(self.books["stack"].targets[i + 1] - self.books["stack"].dayw[i])
        return bool((diff > 1e-9).any() and not (diff >= BAND - 1e-12).any())

    def booked_line(self, s, label="UNPROVEN", error=None, restated=False, warnings=(), rebalances=None) -> str:
        parts = []
        if error:
            parts.append(f"ERROR: {error}")
        parts.append(self.holds("stack", s))
        parts.append(f"today {pct(self.today('stack', s), 2)} (control {pct(self.today('control', s), 2)})")
        parts.append(self.total_text(s))
        if self.rebalances(s) if rebalances is None else rebalances:
            parts.append(f"rebalances at the open of {day(nxt(s))}")
        if restated:
            parts.append("restated (see status)")
        if warnings:
            parts.append("WARNING: " + " and ".join(warnings))
        return f"Stack 2 [SHADOW, {label}] {day(s)}: " + "; ".join(parts) + "."

    def first_run_line(self, label="UNPROVEN") -> str:
        t = self.first
        return (f"Stack 2 [SHADOW, {label}] {day(t)}: holds nothing yet; at the open of {day(nxt(t))} it buys "
                f"{self.queue_holds_banded('stack', t)}, its control {self.queue_holds_banded('control', t)}.")

    def last_booked_tail(self, b) -> str:
        return f"last booked {day(b)}: {self.holds('stack', b)}; {self.total_text(b)}."


def _guard_round(x: float, dec: int) -> None:
    v = abs(x) * 10 ** dec
    if abs((v - math.floor(v)) - 0.5) < 1e-6:
        raise Ambiguous(f"{x} sits on a rounding boundary at {dec} decimals")


def pct(x: float, dec: int) -> str:
    """Spec 13.1: a signed percentage with `dec` decimals; a value that rounds to zero prints +0.00% (or +0.0%)."""
    v = 100.0 * float(x)
    _guard_round(v, dec)
    s = f"{v:+.{dec}f}"
    if float(s) == 0.0:
        s = "+" + f"{0.0:.{dec}f}"
    return s + "%"


def holds_text(H) -> str:
    """Spec 13.1: <n_long> long / <n_short> short (gross <g>%), g = round(100 x sum |H|)."""
    H = np.asarray(H, dtype=float)
    if ((np.abs(H) > TOL) & (np.abs(H) < 1e-9)).any():
        raise Ambiguous("a held weight is float dust")
    g = 100.0 * float(np.abs(H).sum())
    _guard_round(g, 0)
    return f"{int((H > TOL).sum())} long / {int((H < -TOL).sum())} short (gross {int(round(g))}%)"


def warn_p95(dd: float, p95: float) -> str:
    return (f"{100 * dd:.1f}% below its peak, past the counted run's 95% one-year level ({100 * p95:.1f}%); "
            "a review is due")


def warn_p99(dd: float, p99: float) -> str:
    return (f"{100 * dd:.1f}% below its peak, past the counted run's 99% one-year level ({100 * p99:.1f}%); "
            "a review is due")


WARN_NOTICE = "behind its control at 12 month-ends running; a review is due"


def drawdown(daily_net: pd.Series) -> pd.Series:
    """Spec 11.6: the fall from the running peak of prod(1 + daily_net) since the first trade."""
    eq = np.cumprod(1.0 + daily_net.to_numpy())
    peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    return pd.Series(1.0 - eq / peak, index=daily_net.index)


# ====================================================================================================== decide_at's answer
def window_of(live, n: int):
    """window(as_of(data, t), INPUT_SESSIONS): the spec writes the signature window(data, end, n=INPUT_SESSIONS,
    keep=None) and calls it window(as_of(live, d), INPUT_SESSIONS); the window ends at the blank t+1 either way."""
    window = new("qlab.stackbot.data", "window")
    params = list(inspect.signature(window).parameters)
    if len(params) > 1 and params[1] == "end":
        last = pd.Timestamp(live.sessions[-1])
        for end in (last, live.D - 1, str(last.date())):
            try:
                return window(live, end, n=n)
            except (TypeError, ValueError, KeyError):
                continue
        raise AssertionError("[adapter] window(data, end, n=...) refused the last session as a date and an index")
    return window(live, n)


def decided(ret, live, d, n: int) -> dict:
    """decide_at's answer (one Decision per sleeve, its indices those of the window) as
    {sleeve: (cash, long names, short names, choice names)}; a dict by sleeve or a sequence of Decisions."""
    w = window_of(live, n)
    keys = [str(k) for k in w.keys]
    assert day(w.sessions[-1]) == day(nxt(d)), "[adapter] the window does not end at the blank next session"
    if isinstance(ret, dict):
        items = list(ret.items())
    else:
        items = [(x.sleeve, x) for x in ret]
    out = {}
    for s, x in items:
        if isinstance(x, (list, tuple)):
            assert len(x) == 1, f"{s}: {len(x)} decisions at {d}"
            x = x[0]
        assert int(x.decide) == w.D - 2, f"{s}: decide {x.decide} is not t's index in the window ({w.D - 2})"
        out[str(s)] = (bool(x.cash), tuple(sorted(keys[i] for i in np.asarray(x.long, dtype=int))),
                       tuple(sorted(keys[i] for i in np.asarray(x.short, dtype=int))),
                       tuple(sorted(keys[i] for i in np.asarray(x.choice, dtype=int))))
    return out


def force_start(cfg, when: str):
    """The config with another `start` (load refuses one before 2026-11-30; a positions-only bot and the no-look test
    need one), of the same type as the loaded value."""
    cur = cfg.start
    ts = S(when)
    if isinstance(cur, str):
        value = day(ts)
    elif isinstance(cur, pd.Timestamp):
        value = ts
    elif hasattr(cur, "isoformat"):
        value = ts.date()
    else:
        value = day(ts)
    try:
        return dataclasses.replace(cfg, start=value)
    except Exception:  # noqa: BLE001 - a frozen or validating config: set it directly
        out = copy.copy(cfg)
        object.__setattr__(out, "start", value)
        return out
