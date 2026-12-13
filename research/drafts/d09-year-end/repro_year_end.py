"""D09 across the 2026/2027 year boundary: a reproduction on a copy of the data (research/drafts/d09-year-end/NOTE.md).

PAPER ONLY. No network (sockets and requests are switched off in this process), no keys (the mirror's key reader is
replaced by one that refuses), no Discord (a recording notifier). The bot's ledger, cache and paper book live in a
fresh folder given with --root; the live var/ is never opened.

What runs is D09's own live code path: StockBot.run_due at a tick schedule, with qlab.stockbot.bot.AlpacaProvider,
feed.LiveSource, feed.BotCache and qlab.stocks.panel.build_stock_panel, and the real config/stockbot.yaml (read only).
Only Alpaca is faked: its answers are the research caches up to their end (2026-11-27) and made-up sessions after it
(random walks from each name's last real close; nothing computed from them is evidence about markets). The fund
bots' daily files (qlab.data.store) are extended the same way in memory, as the fund tick's refresh would extend them.

Run it from a worktree's root whose data/cache is a copy (never a link to the live cache):

    PYTHONPATH=$PWD /path/to/python research/drafts/d09-year-end/repro_year_end.py --root /tmp/run-a \
        --first 2026-12-14 --last 2027-01-07 --paper-from 2026-12-14 --out /tmp/run-a.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import socket
import sys
import time
from pathlib import Path

HERE = Path.cwd().resolve()
sys.path.insert(0, str(HERE))


def _no_network(*args, **kwargs):
    raise RuntimeError("the year-end reproduction never uses the network")


socket.socket.connect = _no_network                     # before anything else is imported
socket.create_connection = _no_network

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import requests  # noqa: E402

requests.Session.request = _no_network
requests.request = _no_network

import qlab  # noqa: E402
from qlab import cal  # noqa: E402
from qlab import config as lab_config  # noqa: E402
from qlab.data import minute, stocks, store  # noqa: E402
from qlab.stocks import panel as panel_mod  # noqa: E402
from qlab.stockbot import bot as sb  # noqa: E402
from qlab.stockbot import clock, feed  # noqa: E402
from qlab.stockbot import config as sb_config  # noqa: E402
from qlab.stockbot import mirror as mirror_mod  # noqa: E402

NY = "America/New_York"
REAL_END = pd.Timestamp(stocks.END)                     # 2026-11-27: the research caches end here
SYNTH_LAST = pd.Timestamp("2027-02-12")
SESS = cal.sessions(REAL_END + pd.Timedelta(days=1), SYNTH_LAST)
FIRST_SYNTH = SESS[0]
BOND_LIKE = {"TLT": -0.2, "IEF": -0.1, "SHY": 0.0, "GLD": 0.1, "HYG": 0.3, "LQD": 0.1}


def guard() -> None:
    """Refuse to run anywhere near the live folder or its cache."""
    assert Path(qlab.__file__).resolve().parent.parent == HERE, f"qlab is imported from {qlab.__file__}, not {HERE}"
    assert lab_config.ROOT.resolve() == HERE, lab_config.ROOT
    live = (Path.home() / "coinflip-lab").resolve()
    assert HERE != live, "never in the live folder"
    for p in (lab_config.CACHE, lab_config.CACHE / "stocks", lab_config.CACHE / "minute", lab_config.CACHE / "daily"):
        assert not p.is_symlink(), f"{p} is a link; the reproduction needs a copy of the cache"
        assert live not in p.resolve().parents, f"{p} resolves into the live folder"


def _refuse_keys(*args, **kwargs):
    raise RuntimeError("no keys in a reproduction")


mirror_mod.adapter_from_env = _refuse_keys


def _seed(name: str) -> int:
    return int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)


def _stamp(ts) -> str:
    return pd.Timestamp(ts).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _day_stamp(day) -> str:
    return _stamp(pd.Timestamp(day).tz_localize(NY))


_market = np.random.default_rng(20261231)
MKT_NIGHT = dict(zip(SESS, _market.normal(0.0002, 0.004, len(SESS))))
MKT_DAY = dict(zip(SESS, _market.normal(0.0002, 0.007, len(SESS))))


def bars_of_day(day, o: float, c: float, volume: float, rng) -> list[dict]:
    """A session's 15-minute bars walking from the open o to the close c (a Brownian bridge): the first bar opens at
    o and the last closes at c exactly."""
    minutes = panel_mod.EARLY_CLOSE_MINUTES if cal.is_early_close(day) else panel_mod.SESSION_MINUTES
    nb = minutes // 15
    walk = np.concatenate([[0.0], np.cumsum(rng.normal(0, 0.0015, nb))])
    bridge = walk - np.linspace(0, 1, nb + 1) * walk[-1]
    path = np.exp(np.log(o) + np.linspace(0, 1, nb + 1) * (np.log(c) - np.log(o)) + bridge)
    path[0], path[-1] = o, c
    opening = cal.session_open(day)
    out = []
    for b in range(nb):
        bo, bc = float(path[b]), float(path[b + 1])
        v = float(max(100, round(volume / nb * rng.uniform(0.6, 1.4))))
        out.append({"t": _stamp(opening + pd.Timedelta(minutes=15 * b)), "o": round(bo, 4),
                    "h": round(max(bo, bc) * (1 + abs(rng.normal(0, 0.0008))), 4),
                    "l": round(min(bo, bc) * (1 - abs(rng.normal(0, 0.0008))), 4), "c": round(bc, 4), "v": v,
                    "n": float(max(1, round(v / 100))), "vw": round((bo + bc) / 2, 4)})
    out[0]["o"], out[-1]["c"] = round(o, 4), round(c, 4)
    return out


class World:
    """The real research data up to its end and made-up sessions after it, deterministic per name."""

    def __init__(self):
        self._stock: dict = {}
        self._fund: dict = {}
        self._flat: dict = {}
        self._orig_load = store.load

    # ---------------------------------------------------------------- stocks
    def stock(self, key: str):
        """(daily rows as Alpaca returns them, with c_split, c_div and c_all; 15-minute bars of made-up sessions)."""
        if key in self._stock:
            return self._stock[key]
        path = stocks.DAILY_DIR / f"{key}.csv.gz"
        if not path.exists():
            self._stock[key] = (pd.DataFrame(columns=["t", "o", "h", "l", "c", "v", "n", "vw", "c_split", "c_div",
                                                      "c_all", "ts"]), [])
            return self._stock[key]
        real = pd.read_csv(path)
        alla = stocks.ALL_DIR / f"{key}.csv.gz"
        if alla.exists():
            real = real.merge(pd.read_csv(alla)[["t", "c_all"]], on="t", how="left")
        else:
            real["c_all"] = np.nan
        real["c_all"] = real["c_all"].fillna(real["c"])
        real["ts"] = pd.to_datetime(real["t"], utc=True, format="ISO8601")
        days = real["ts"].dt.tz_convert(NY).dt.normalize().dt.tz_localize(None)
        rows, bars = [], []
        if len(real) and days.max() >= REAL_END - pd.Timedelta(days=7):     # a stock still trading at the end
            rng = np.random.default_rng(_seed(key))
            beta = rng.uniform(0.6, 1.4)
            prev = float(real["c"].iloc[-1])
            volume = float(real["v"].tail(20).median())
            for day in SESS:
                o = prev * (1 + beta * MKT_NIGHT[day] + rng.normal(0, 0.006))
                c = o * (1 + beta * MKT_DAY[day] + rng.normal(0, 0.012))
                b = bars_of_day(day, o, c, volume * rng.uniform(0.7, 1.3), rng)
                v = sum(x["v"] for x in b)
                rows.append({"t": _day_stamp(day), "o": round(o, 4), "h": max(x["h"] for x in b),
                             "l": min(x["l"] for x in b), "c": round(c, 4), "v": v, "n": sum(x["n"] for x in b),
                             "vw": round(sum(x["vw"] * x["v"] for x in b) / v, 4)})
                bars += b
                prev = round(c, 4)
        synth = pd.DataFrame(rows)
        if len(synth):
            synth["c_split"] = synth["c_div"] = synth["c_all"] = synth["c"]
            synth["ts"] = pd.to_datetime(synth["t"], utc=True, format="ISO8601")
        daily = pd.concat([real, synth], ignore_index=True) if len(synth) else real
        bars_df = pd.DataFrame(bars)
        if len(bars_df):
            bars_df["ts"] = pd.to_datetime(bars_df["t"], utc=True, format="ISO8601")
        self._stock[key] = (daily, bars_df)
        return self._stock[key]

    # ---------------------------------------------------------------- funds
    def fund(self, fund: str):
        """(the fund bots' daily frame extended past its end; 15-minute bars of every session after REAL_END)."""
        if fund in self._fund:
            return self._fund[fund]
        frame = self._orig_load(fund)
        rng = np.random.default_rng(_seed(fund))
        beta = BOND_LIKE.get(fund, 1.0)
        prev = float(frame["close"].iloc[-1])
        extra, bars = [], []
        for day in SESS:
            if day in frame.index:
                o, c = float(frame.loc[day, "open"]), float(frame.loc[day, "close"])
                b = bars_of_day(day, o, c, float(frame.loc[day, "volume"]) or 1e6, rng)
            else:
                o = prev * (1 + beta * MKT_NIGHT[day] + rng.normal(0, 0.002))
                c = o * (1 + beta * MKT_DAY[day] + rng.normal(0, 0.004))
                b = bars_of_day(day, o, c, 5e6, rng)
                extra.append({"date": day, "open": round(o, 6), "high": max(x["h"] for x in b),
                              "low": min(x["l"] for x in b), "close": round(c, 6), "adj_close": round(c, 6),
                              "volume": float(sum(x["v"] for x in b)), "dividend": 0.0, "split": 0.0})
            bars += b
            prev = c
        if extra:
            add = pd.DataFrame(extra).set_index("date")
            add.index.name = frame.index.name
            frame = pd.concat([frame, add[frame.columns]])
        bars_df = pd.DataFrame(bars)
        bars_df["ts"] = pd.to_datetime(bars_df["t"], utc=True, format="ISO8601")
        self._fund[fund] = (frame, bars_df)
        return self._fund[fund]

    def flat(self, name: str) -> pd.DataFrame:
        """VIX and the T-bill series carried flat past their end."""
        if name not in self._flat:
            frame = self._orig_load(name)
            later = [d for d in SESS if d > frame.index.max()]
            if later:
                add = pd.DataFrame([frame.iloc[-1].to_dict()] * len(later), index=pd.DatetimeIndex(later))
                add.index.name = frame.index.name
                frame = pd.concat([frame, add])
            self._flat[name] = frame
        return self._flat[name]

    def load(self, name: str) -> pd.DataFrame:
        if name in panel_mod.FUNDS:
            return self.fund(name)[0].copy()
        if name in ("VIX", "^IRX"):
            return self.flat(name).copy()
        return self._orig_load(name)


class FakeAlpaca:
    """Answers qlab.data.minute._get's requests from the World, as Alpaca's market-data API would at `now` (the free
    feed's 15-minute delay; a daily bar in progress shows only its open)."""

    def __init__(self, world: World, provider: sb.AlpacaProvider):
        self.world = world
        self.now = None
        self.calls = 0
        self.paths: list[str] = []
        asof, ticker = provider._asof(), provider._ticker()
        self.key_of = {}
        for k, t in ticker.items():
            self.key_of[(t, feed._asof_or_none(asof.get(k)))] = k
        self.keys = set(ticker)

    def key(self, sym: str, asof) -> str:
        k = self.key_of.get((sym, asof if isinstance(asof, str) and asof else None))
        return k if k is not None else sym

    def __call__(self, path, params, session=None):
        assert minute._PATH.fullmatch(path), path
        self.calls += 1
        self.paths.append(path)
        if path == "/v1/corporate-actions":
            return {"corporate_actions": {"cash_dividends": [], "forward_splits": [], "reverse_splits": [],
                                          "spin_offs": []}, "next_page_token": None}
        if path.endswith("/quotes"):
            return {"quotes": [], "next_page_token": None}
        if path == "/v2/stocks/bars":
            syms = params["symbols"].split(",")
            return {"bars": {s: self.rows(s, params) for s in syms}, "next_page_token": None}
        return {"bars": self.rows(path.split("/")[3], params), "next_page_token": None}

    def rows(self, sym: str, params: dict) -> list[dict]:
        key = self.key(sym, params.get("asof"))
        start, end = pd.Timestamp(params["start"]), pd.Timestamp(params["end"])
        now = self.now.tz_convert("UTC")
        if params["timeframe"] == "15Min":
            if key in panel_mod.FUNDS:
                df = self.world.fund(key)[1]
            elif key in self.keys:
                df = self.world.stock(key)[1]
            else:
                return []
            if not len(df):
                return []
            ok = (df["ts"] >= start) & (df["ts"] <= end) & (df["ts"] <= now - pd.Timedelta(minutes=30))
            return df.loc[ok, ["t", "o", "h", "l", "c", "v", "n", "vw"]].to_dict("records")
        if params["timeframe"] != "1Day":
            raise AssertionError(params)
        if key in panel_mod.FUNDS:
            f = self.world.fund(key)[0]
            idx = pd.DatetimeIndex(f.index).tz_localize(NY).tz_convert("UTC")
            df = pd.DataFrame({"t": idx.strftime("%Y-%m-%dT%H:%M:%SZ"), "o": f["open"].to_numpy(),
                               "h": f["high"].to_numpy(), "l": f["low"].to_numpy(), "c": f["close"].to_numpy(),
                               "v": f["volume"].to_numpy(), "n": 0.0, "vw": np.nan, "ts": idx})
        elif key in self.keys:
            df = self.world.stock(key)[0]
            col = {"raw": "c", "split": "c_split", "dividend": "c_div", "all": "c_all"}[params.get("adjustment", "raw")]
            df = df.assign(c=df[col])
        else:
            return []
        if not len(df):
            return []
        df = df[(df["ts"] >= start) & (df["ts"] <= end) & (df["ts"] <= now)].copy()
        if len(df):                                     # a daily bar in progress: its open only, until it is complete
            days = df["ts"].dt.tz_convert(NY).dt.normalize().dt.tz_localize(None)
            closes = pd.DatetimeIndex([cal.session_close(d) for d in days]).tz_convert("UTC")
            open_bar = (closes + feed.FEED_DELAY) > now
            if open_bar.any():
                for col in ("h", "l", "c", "v", "n", "vw"):
                    df.loc[np.asarray(open_bar), col] = np.nan
        return df[["t", "o", "h", "l", "c", "v", "n", "vw"]].to_dict("records")


class RecordingNotifier:
    def __init__(self):
        self.sent = []

    def send(self, severity, title, body="", fields=None):
        self.sent.append({"severity": severity, "title": title, "body": body})
        return {"delivered": False}


def ticks(T) -> list[pd.Timestamp]:
    """A tick schedule for one session: each phase's time plus a minute, then retries every 20 minutes."""
    t = clock.times(T)
    out = [t["OPEN_BOOK"], t["DECIDE"], t["CLOSE_BOOK"], t["REFRESH"]]
    out += [t["CHECK"] + pd.Timedelta(minutes=20 * i) for i in range(7)]
    return [x + pd.Timedelta(minutes=1) for x in out]


def session_report(bot: sb.StockBot, T, rid: str) -> dict:
    import sqlite3
    day = f"{pd.Timestamp(T):%Y-%m-%d}"
    phases = {}
    for ph in clock.PHASES:
        p = bot.ledger.phase(T, ph)
        if p is None:
            phases[ph] = None
            continue
        det = json.loads(p["detail"] or "{}")
        phases[ph] = {"status": p["status"], "attempts": p["attempts"],
                      "detail": {k: v for k, v in det.items() if k != rid}}
    rec = bot.ledger.session_record(T)
    decisions = sorted((d["book"], d["key"], d["action"], round(float(d["target"] or 0), 12), d["reason"])
                       for d in bot.ledger.decisions(T, rid) if d["phase"] == "DECIDE")
    targets = {}
    for book in ("rule", "control"):
        entries = bot.ledger.entries(T, rid, book)
        targets[book] = {k: [round(float(v[0]), 12), round(float(v[1]), 12), v[2], entries.get(k)]
                         for k, v in sorted(bot.ledger.targets(T, rid, book).items())}
    marks = {book: bot.ledger.mark(T, rid, book) for book in ("rule", "control")}
    paper = None
    if bot.paths.paper_db.exists():
        with sqlite3.connect(f"file:{bot.paths.paper_db}?mode=ro", uri=True) as con:
            paper = {"orders": [list(r) for r in con.execute(
                         "SELECT ticker, side, target_weight FROM orders WHERE session=? ORDER BY ticker", (day,))],
                     "fills": con.execute("SELECT COUNT(*) FROM fills WHERE session=?", (day,)).fetchone()[0],
                     "parity_rows": con.execute("SELECT COUNT(*), SUM(ok) FROM parity WHERE session=?",
                                                (day,)).fetchone(),
                     "epochs": [list(r) for r in con.execute("SELECT epoch, first_session, ended_from, end_cause "
                                                            "FROM epochs")]}
    return {"session": day, "phases": phases, "clean": None if rec is None else rec["clean"],
            "why": None if rec is None else rec["why"], "decisions": decisions, "targets": targets,
            "marks": {b: (None if m is None else {k: m[k] for k in ("equity", "ret", "pnl", "cost", "held")})
                      for b, m in marks.items()}, "paper": paper}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True, help="a fresh folder for the bot's ledger, cache and paper book")
    ap.add_argument("--first", default="2026-12-14", help="the first session the bot runs")
    ap.add_argument("--last", default="2027-01-07", help="the last session the bot runs")
    ap.add_argument("--paper-from", default="2026-12-14", help="seed stage paper from this session ('' for shadow)")
    ap.add_argument("--out", required=True, help="where the JSON result goes")
    args = ap.parse_args()
    guard()
    root = Path(args.root).resolve()
    assert not root.exists() or not any(root.iterdir()), f"{root} is not empty"
    assert (Path.home() / "coinflip-lab").resolve() not in root.parents, "the bot's folder must be outside the live one"
    world = World()
    store.load = world.load                             # the fund bots' daily files, extended in memory only
    sb.LIVE_TWINS = 40                                  # the weekly live twins test, smaller (as in the replay test)
    cfg = sb_config.load()
    note = RecordingNotifier()
    provider = sb.AlpacaProvider()
    fake = FakeAlpaca(world, provider)
    provider.get = fake
    bot = sb.StockBot(cfg, sb.BotPaths(root), note, provider, dry_run=True)
    first, last = pd.Timestamp(args.first), pd.Timestamp(args.last)
    rid = cfg.rules[0].id
    log = {"args": vars(args), "code": str(HERE), "refresh_before": [], "ticks": [], "sessions": [], "alerts": []}
    t0 = time.time()
    try:
        # 1. the bot's cache for the sessions between the research caches' end and the first session it runs
        for T in cal.sessions(FIRST_SYNTH, first - pd.Timedelta(days=1)):
            fake.now = clock.times(T)["REFRESH"] + pd.Timedelta(minutes=1)
            res = bot.provider.refresh(bot, T, fake.now)
            log["refresh_before"].append({"session": f"{T:%Y-%m-%d}", "errors": res["error_count"]})
            print(f"{time.time() - t0:7.0f}s refresh {T:%Y-%m-%d}: {res['error_count']} error(s)", flush=True)
            assert res["error_count"] == 0, res
        # 2. stage paper from --paper-from (a seeded copy, cause dry_run: the live ledger is never touched)
        if args.paper_from:
            seeded = sb.seed_paper_stage(bot, pd.Timestamp(args.paper_from), "dry_run")
            log["paper_seed"] = seeded
        # 3. the days, tick by tick, as the live runner calls the bot
        for T in cal.sessions(first, last):
            sent_before = len(note.sent)
            for t in ticks(T):
                fake.now = t
                out = bot.run_due(t, live_clock=lambda t=t: t)
                busy = {k: v for k, v in out.items() if v and k != "idle"}
                if busy:
                    log["ticks"].append({"at": str(t), **busy})
                    print(f"{time.time() - t0:7.0f}s {t:%Y-%m-%d %H:%M} {busy}", flush=True)
            rep = session_report(bot, T, rid)
            rep["alerts"] = [x for x in note.sent[sent_before:] if x["severity"] != "INFO"]
            rep["messages"] = [x["title"] for x in note.sent[sent_before:]]
            log["sessions"].append(rep)
        log["stage_events"] = [{k: e[k] for k in ("id", "to_stage", "effective_session", "cause")}
                               for e in sb.stage_mod.events(bot.ledger)]
        log["incidents"] = [{k: i[k] for k in ("session", "cause", "what")} for i in bot.ledger.incidents()]
        log["clean_counts"] = bot.ledger.clean_counts()
    finally:
        bot.close()
        log["seconds"] = round(time.time() - t0, 1)
        log["fake_calls"] = fake.calls
        Path(args.out).write_text(json.dumps(log, indent=1, default=str))
    print(f"done in {time.time() - t0:.0f}s -> {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
