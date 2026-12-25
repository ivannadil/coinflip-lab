"""The stack bot on the lab's stored data, positions only (BOT-SPEC 17 J, C11, 6.4 and acceptance step 6).

PAPER research. Nothing here computes a return, a cost or an equity of card H043 on real prices: on the stored
2016-2021 data the bot runs with positions_only=True and book.dollars and run_ls are patched to raise (J5); the
assembly and year-boundary checks compare data arrays; the timing test books only sessions after 2026-11-27, whose
prices come from a fake market-data host (made-up). Skipped when the research caches are not stored. No network: a
tripwire fails any test that reaches for it.

Nothing here writes into data/cache, which may be the live lab's own (a symlink in a worktree): for the whole module
every writer of the research caches raises, and the research panel's bar cache (panel._cache_dir, which
panel.load_year_bars rewrites when a year's file is stale) is a temporary copy-on-write clone of the stored one. The
last test fails if any file under data/cache changed while the module ran (review NOTE: "never write into data/cache").
"""
from __future__ import annotations

import functools
import socket
import time

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import stocks
from qlab.stackbot import bot as B
from qlab.stackbot import book, clock, data as D, decide as DEC

from .test_stackbot_build import CARD, MONTHLY, PARAMS, FakeAlpaca, at, cfg, days, ny  # noqa: F401

HAVE_CACHES = (stocks.DAILY_DIR.exists() and any(stocks.DAILY_DIR.glob("*.csv.gz")) and stocks.MANIFEST15.exists())
pytestmark = pytest.mark.skipif(not HAVE_CACHES, reason="the research caches are not stored here")


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    import requests

    def refuse(*args, **kwargs):
        raise AssertionError("a stack-bot test reached for the network")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(requests.Session, "request", refuse)


def _cache_files() -> dict:
    """Every file under data/cache, by path: its size and modification time (what the last test compares)."""
    root = stocks.ROOT.parent
    return {str(p.relative_to(root)): (p.stat().st_size, p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}


@pytest.fixture(scope="module", autouse=True)
def research_caches_read_only(tmp_path_factory):
    """For the whole module: the research caches' writers raise, and the panel's bar cache is a temporary clone."""
    import shutil
    import subprocess
    from qlab.data import store
    from qlab.stocks import panel
    before = _cache_files()
    temp = tmp_path_factory.mktemp("research-bars")
    real = panel._cache_dir(30)
    (temp / "bars30").mkdir()
    for f in sorted(real.glob("*.npz")) if real.exists() else []:
        try:                                         # APFS clone: no space, and never the stored file itself
            subprocess.run(["cp", "-c", str(f), str(temp / "bars30" / f.name)], check=True, capture_output=True)
        except (OSError, subprocess.SubprocessError):
            shutil.copy2(f, temp / "bars30" / f.name)

    def forbidden(name):
        def refuse(*args, **kwargs):
            raise AssertionError(f"{name} writes the lab's research caches; this module must not")
        return refuse
    mp = pytest.MonkeyPatch()
    mp.setattr(panel, "_cache_dir", lambda bar_minutes: temp / f"bars{bar_minutes}")
    for mod, name in ((store, "_write"), (store, "refresh"), (stocks, "_write"), (stocks, "_note"),
                      (stocks, "download_bars15"), (stocks, "download_daily"), (stocks, "rank")):
        mp.setattr(mod, name, forbidden(f"{mod.__name__}.{name}"))
    try:
        yield before
    finally:
        mp.undo()


@functools.lru_cache(maxsize=1)
def stored_2021():
    from qlab.stocks.ls_data import build_ls_data
    return build_ls_data("2021-12-31")


def _names(keys, idx) -> list[str]:
    return sorted(str(keys[int(i)]) for i in np.asarray(idx).reshape(-1))


HOLE = "2021-10-25"            # the one stored session with more than 2% of the universe without a bar (119 of 200)
SEGMENTS = (("2021-03-16", "2021-10-22"), ("2021-10-26", "2021-12-30"))
THIN_DAYS = D.thin_days


def beside_the_hole(live, i, ahead=True):
    """thin_days without the hole. The counted run decided with it inside its year of data; the bot refuses to since
    2026-12-25 (bank B049). What this module compares is the decisions, so the runs after the hole pass over it;
    test_j_the_bot_refuses_a_month_end_after_the_hole pins the refusal."""
    return {d: v for d, v in THIN_DAYS(live, i).items() if d != HOLE}


@pytest.fixture(scope="module")
def j_run(tmp_path_factory):
    """The bot over 2021 on the stored data, positions only, with the money path patched to raise: a first run on
    2021-03-16 and every session to 2021-10-25, where the stored data lack the bars of 119 of the 200 stocks (the bot
    refuses to book it and, on a file that never changes, waits there), then a second bot with its first run on
    2021-10-26 and every session to 2021-12-30."""
    import inspect
    from qlab.stocks import ls_engine
    full = stored_2021()
    mp = pytest.MonkeyPatch()
    real_run_ls = ls_engine.run_ls
    calls = {"refused": 0, "fingerprint": 0}

    def never(*args, **kwargs):
        calls["refused"] += 1
        raise AssertionError("the money path ran on the stored research data")

    def only_the_fingerprint(*args, **kwargs):
        """run_ls is allowed only inside fingerprint.behaviour_sha (the made-up data of every run's code check)."""
        if any(f.function == "behaviour_sha" and f.filename.endswith("fingerprint.py") for f in inspect.stack()[1:3]):
            calls["fingerprint"] += 1
            return real_run_ls(*args, **kwargs)
        return never()
    confs = [cfg(start=pd.Timestamp(a)) for a, _ in SEGMENTS]          # sealed before the patch
    mp.setattr(book, "dollars", never)
    mp.setattr(ls_engine, "run_ls", only_the_fingerprint)
    mp.setattr(D, "thin_days", beside_the_hole)
    timings = {}
    bots = []
    try:
        for (a, z), conf in zip(SEGMENTS, confs):
            b = B.StackBot(conf, tmp_path_factory.mktemp("j"), D.SyntheticProvider(full), positions_only=True)
            for d in days(a, HOLE if z < HOLE else z):
                t0 = time.monotonic()
                b.run(at(d))
                timings[d] = time.monotonic() - t0
            bots.append(b)
        yield bots, full, timings, calls
        for b in bots:
            b.close()
    finally:
        mp.undo()


def test_j1_every_stored_decision_is_the_cards_decision_on_the_whole_history(j_run):
    bots, full, _, _ = j_run
    whole = DEC.make_strategy(PARAMS).all_decisions(full)
    keys = [str(k) for k in full.keys]
    sess = pd.DatetimeIndex(full.sessions)
    ref = {(sid, f"{sess[d.decide]:%Y-%m-%d}"): d for sid, ds in whole.items() for d in ds}
    first_run = ({("2021-02-26", s) for s in MONTHLY} | {("2021-03-12", "N2")},
                 {("2021-09-30", s) for s in MONTHLY} | {("2021-10-22", "N2")})
    n = 0
    for b, in_force in zip(bots, first_run):
        stored = b.led.decisions("stack")
        for r in stored:
            x = ref[(r["sleeve"], r["decide"])]
            assert (bool(r["cash"]), r["choice"], r["long"], r["short"]) == \
                (bool(x.cash), _names(keys, x.choice), _names(keys, x.long), _names(keys, x.short)), \
                (r["sleeve"], r["decide"])
            n += 1
        assert {(r["decide"], r["sleeve"]) for r in stored if r["first_run"]} == in_force
    want = sum(9 + sum(len(clock.deciding_sleeves(x)) for x in days(a, HOLE if z < HOLE else z)[1:])
               for a, z in SEGMENTS)
    assert n == want == 97 + 34           # each first run's nine, then every decision day each bot ran on


def test_j2_the_bots_held_weights_are_held_weights_on_the_whole_history_outside_stop_windows(j_run):
    bots, full, _, _ = j_run
    sess = pd.DatetimeIndex(full.sessions)
    keys = [str(k) for k in full.keys]
    col = {k: j for j, k in enumerate(keys)}
    st = DEC.make_strategy(PARAMS)
    stops = st.stop_events(full)
    report = []
    for b, (a, z) in zip(bots, SEGMENTS):
        first_trade = days(a, "2021-12-31")[1]
        n, d = st.held_weights(full, None, start=int(sess.get_loc(pd.Timestamp(first_trade))))
        windows = []                     # R9: a stop is known only 5 sessions after the last bar, at the run of L+5
        for L, k in stops:
            if sess[L] >= pd.Timestamp(first_trade):
                windows.append((keys[k], sess[L + 1], sess[min(L + 5, len(sess) - 1)]))
        excluded, compared = 0, 0
        for s in days(first_trade, z):
            i = int(sess.get_loc(pd.Timestamp(s)))
            hn, hd = np.zeros(len(keys)), np.zeros(len(keys))
            for k, (x, y) in b.led.held("stack", s).items():
                hn[col[k]], hd[col[k]] = x, y
            skip = np.zeros(len(keys), dtype=bool)
            for k, x, y in windows:
                if x <= pd.Timestamp(s) <= y:
                    skip[col[k]] = True
            excluded += int(skip.sum())
            diff = np.maximum(np.abs(hn - n[i]), np.abs(hd - d[i]))
            assert diff[~skip].max(initial=0.0) <= 1e-12, (s, keys[int(np.argmax(np.where(skip, 0, diff)))])
            compared += 1
        report.append(f"{first_trade}..{z}: {compared} sessions, stop windows excluded ({excluded} key-days): "
                      + (", ".join(f"{k} {x:%Y-%m-%d}..{y:%Y-%m-%d}" for k, x, y in windows) or "none"))
    print("\n[J2] " + "\n[J2] ".join(report))


def test_j_the_stored_hole_of_2021_10_25_is_refused_as_live_data_would_be(j_run):
    import re
    bots, full, _, _ = j_run
    row = bots[0].led.session(HOLE)
    assert row["book_status"] == "PENDING" and bots[0].led.session("2021-10-22")["book_status"] == "DONE"
    m = re.fullmatch(r"not booked \(Alpaca had no daily bar for (\d+) of (\d+) stocks at 16:18 New York\)",
                     row["last_error"])
    assert m and int(m.group(1)) >= 119 and int(m.group(2)) >= 200, row["last_error"]   # the universe's 119 of 200


def test_j_the_bot_refuses_a_month_end_after_the_hole(j_run, monkeypatch):
    """119 of 200 stocks have no bar on 2021-10-25, which 2021-10-29's decisions read: no decision, and the day named."""
    monkeypatch.setattr(D, "thin_days", THIN_DAYS)
    b, t = j_run[0][1], pd.Timestamp("2021-10-29")
    live = b.provider.live_data(b, t, pd.Timestamp(b.led.meta()["history_from"]))
    rep = b._look_back(b._report(t, live, at("2021-10-29"), None, book_part=False), live)
    assert rep.decision_reasons(True, True) == [
        ("NO_DECISION_THIN", "no decision (missing prices: 119 of 200 stocks on 2021-10-25)")]


def test_j3_every_2021_decision_on_its_window_is_the_decision_on_the_whole_history():
    full = stored_2021()
    whole = DEC.make_strategy(PARAMS).all_decisions(full)
    sess = pd.DatetimeIndex(full.sessions)
    keys = [str(k) for k in full.keys]
    ref = {(sid, int(d.decide)): d for sid, ds in whole.items() for d in ds}
    n = 0
    for i in range(len(sess) - 1):
        if sess[i].year != 2021:
            continue
        sleeves = clock.deciding_sleeves(sess[i])
        if not sleeves:
            continue
        w = DEC.decision_window(full, i)
        got = DEC.decide_at(DEC.make_strategy(PARAMS), full, i, sleeves, window=w)
        wk = [str(k) for k in w.keys]
        for sid in sleeves:
            a, x = got[sid], ref[(sid, i)]
            assert (bool(a.cash), _names(wk, a.choice), _names(wk, a.long), _names(wk, a.short)) == \
                (bool(x.cash), _names(keys, x.choice), _names(keys, x.long), _names(keys, x.short)), (sid, i)
            n += 1
    want = sum(len(clock.deciding_sleeves(x)) for x in sess[:-1] if x.year == 2021)
    assert n == want == 11 * 8 + 51          # 2021-12-31 trades after the data: 11 month-ends, 51 week-ends


def test_j4_j5_a_decision_day_takes_under_a_minute_and_the_money_path_never_ran(j_run):
    bots, _, timings, calls = j_run
    assert calls["refused"] == 0 and calls["fingerprint"] >= len(timings)   # only the made-up code check ran run_ls
    for b, (a, z) in zip(bots, SEGMENTS):
        assert b.led.marks("stack") == [] and b.led._rows("SELECT * FROM fills") == []
        assert len(b.led._rows("SELECT DISTINCT session FROM held")) == len(days(a, z)) - 1
    month_end = timings["2021-06-30"]
    assert month_end < 60
    print(f"\n[J4] the run of 2021-06-30 (eight monthly sleeves) took {month_end:.1f} s; the slowest run "
          f"{max(timings.values()):.1f} s; all {len(timings)} runs {sum(timings.values()):.0f} s")
    for b in bots:
        assert all(r["result"] == "ok" for r in b.led.checks() if r["kind"] in ("replay_exact", "replay_stored"))


def test_c11_the_bots_assembly_is_build_ls_data_on_stored_data():
    from qlab.data import store
    from qlab.stocks.ls_data import FUNDS, HISTORY_FROM, build_ls_data
    from qlab.stocks.panel import PanelSource
    ref = build_ls_data("2016-12-30")
    frames = {s: store.load(s) for s in FUNDS}
    mine = D.assemble("2016-12-30", HISTORY_FROM, PanelSource(), frames)
    assert D.compare_data(mine, ref) == []
    late = D.assemble("2016-12-30", "2016-06-01", PanelSource(), frames)
    i0 = int(pd.DatetimeIndex(ref.sessions).get_loc(pd.Timestamp("2016-06-01")))
    cols = [list(map(str, ref.keys)).index(k) for k in map(str, late.keys)]
    for name in ("O", "C", "V", "night", "day", "split", "dividend", "has_bar", "U", "rank", "sector"):
        a = np.asarray(getattr(late, name))[1:]
        b = np.asarray(getattr(ref, name))[i0 + 1:, cols]
        assert np.array_equal(a, b, equal_nan=a.dtype.kind == "f"), name     # all but the span's first night
    assert np.array_equal(late.rf, ref.rf[i0:])


def test_the_year_boundary_builds_with_an_empty_2027_on_the_stored_caches(tmp_path):
    from qlab.stockbot import feed
    t = pd.Timestamp("2026-12-31")
    src = D.stack_source(feed.BotCache(tmp_path / "cache"), t)
    frames = {s: f for s, f in D.signal_fund_frames(tmp_path, t, stored_only=True).items()}
    live = D.assemble("2027-01-04", "2026-09-01", src, frames)
    assert live.sessions[-1] == pd.Timestamp("2027-01-04") and live.has_blank_last()
    assert D.blank_problems(live) == []
    assert not (tmp_path / "cache" / "bars30" / "2027.npz").exists()


def test_timing_live_days_on_the_stored_caches_with_a_fake_market_data_host(tmp_path, monkeypatch, capsys):
    """Acceptance 6, on the real research caches: the first run (2026-12-15), an ordinary day and a month-end that is
    also a week-end (all nine sleeves), with the live provider against a fake Alpaca (made-up prices after
    2026-11-27; nothing real is booked) and the stored fund files extended by made-up rows past their last day."""
    import resource
    real_frames = D.signal_fund_frames

    def extended(root, t, stored_only=False):
        out = real_frames(root, t, stored_only)
        for sym, f in out.items():
            if len(f) and f.index[-1] < pd.Timestamp(t) and sym not in D.ALPACA_FUNDS:
                extra = cal.sessions(f.index[-1] + pd.Timedelta(days=1), t)
                out[sym] = pd.concat([f, pd.DataFrame([f.iloc[-1].to_dict()] * len(extra), index=extra)])
        return out
    monkeypatch.setattr(D, "signal_fund_frames", extended)
    fake = FakeAlpaca()
    prov = D.AlpacaProvider(get=fake)
    prov.irx = lambda bot, s: {"retrieved": clock.run_time(s), "last": pd.Timestamp(s)}
    b = B.StackBot(cfg(), tmp_path, prov)
    took = {}
    for d in days("2026-12-15", "2026-12-31"):
        n0, t0 = len(fake.calls), time.monotonic()
        out = b.run(at(d))
        took[d] = (time.monotonic() - t0, len(fake.calls) - n0, out)
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20
    assert took["2026-12-15"][2]["first_run"] == "done"
    assert sorted(took["2026-12-31"][2]["decided"][0]["sleeves"]) == sorted(clock.SLEEVES)
    assert all(v[0] < 240 for v in took.values())
    with capsys.disabled():
        for d, (s, n, _) in took.items():
            print(f"[timing] {d}: {s:.1f} s, {n} requests to the fake host")
        print(f"[timing] peak memory of the test process {peak:.0f} MB")
    b.close()


def test_zz_nothing_under_data_cache_changed(research_caches_read_only):
    """Runs last: no file under data/cache was added, removed or rewritten by this module."""
    after = _cache_files()
    before = research_caches_read_only
    changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
    assert changed == [], changed[:10]
