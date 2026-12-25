"""The second price source (qlab/data/price_check.py; row 4 of the full review of 2026-12-24, the owner's yes of
2026-12-25): the funds' stored prices beside Alpaca's, a flag and nothing else.

What is pinned here: a planted wrong price is named, once; a missing day and a missing dividend are named too; whatever
goes wrong with it, the backup it runs after is complete and no bot is touched; and no bot can read from it. The nightly
download of Cboe's VIX file has ended.

Synthetic prices in a throwaway home; the second source is a stand-in, no network.
"""
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from qlab import backup, cal, config
from qlab.data import minute, price_check, sources, store
from qlab.reports import brief

from .live_fixtures import lab, ny, write_cache  # noqa: F401  (pytest fixture)

WED, THU, MON = "2026-12-23", "2026-12-24", "2026-12-28"
NIGHT = pd.Timestamp("2026-12-24 21:30", tz="America/Los_Angeles")          # the nightly job, after Thursday's close
PAID_LATE = {"SPY": 42}                                                    # days from the ex-date to the payment


class Alpaca:
    """The second source: the lab's own prices as they were when this was made, answered as Alpaca answers. It lists a
    dividend by the day it is paid, not by its ex-date."""

    def __init__(self):
        self.frames = {f: store.load(f) for f in store.UNIVERSE}
        self.calls, self.down = [], None

    def __call__(self, path, params):
        self.calls.append((path, dict(params)))
        if self.down:
            raise minute.MinuteDataError(self.down)
        names = params["symbols"].split(",")
        first, last = pd.Timestamp(params["start"]), pd.Timestamp(params["end"])
        if path == "/v2/stocks/bars":
            assert params["adjustment"] == "split" and params["timeframe"] == "1Day"
            out = {}
            for f in names:
                stamps = self.frames[f].index.tz_localize(cal.NY).tz_convert("UTC")
                out[f] = [{"t": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "o": r.open, "h": r.high, "l": r.low, "c": r.close, "v": 1}
                          for t, r in zip(stamps, self.frames[f].itertuples()) if first <= t <= last and np.isfinite(r.close)]
            return {"bars": out}
        assert path == "/v1/corporate-actions"
        cash = []
        for f in names:
            for day, amount in self.frames[f]["dividend"].items():
                paid = day + pd.Timedelta(days=PAID_LATE.get(f, 5))
                if amount > 0 and first <= paid <= last:
                    cash.append({"symbol": f, "ex_date": f"{day:%Y-%m-%d}", "payable_date": f"{paid:%Y-%m-%d}", "rate": amount})
        return {"corporate_actions": {"cash_dividends": cash}}


class Told:
    def __init__(self):
        self.sent = []

    def send(self, level, title, body="", fields=None):
        self.sent.append((level, title, body))


@pytest.fixture
def two(lab):  # noqa: F811
    """Both sources in agreement, with a dividend of SPY's on Wednesday."""
    write_cache(symbols=tuple(store.UNIVERSE), start="2026-10-01", dividends={("SPY", WED): 1.9, ("TLT", WED): 0.3})
    return lab, Alpaca(), Told()


def change(fund, day, **cells):
    """Edit the lab's own stored file (Yahoo's side)."""
    df = store.load(fund)
    for column, value in cells.items():
        df.loc[pd.Timestamp(day), column] = value
    df.to_csv(store._path(fund), compression="gzip", float_format="%.8f")


def drop(fund, day):
    df = store.load(fund)
    df.drop(index=pd.Timestamp(day)).to_csv(store._path(fund), compression="gzip", float_format="%.8f")


def night(two, at=NIGHT):
    lab, other, told = two  # noqa: F811
    return price_check.nightly(lab.paths, now=at, get=other, notifier=told)


# ------------------------------------------------------------------------------------------------- what it finds
def test_two_sources_that_agree_are_a_quiet_night_with_its_figures(two):
    lab, _, told = two  # noqa: F811
    line = night(two)
    assert (line["funds"], line["sessions"], line["prices"], line["dividends"]) == (21, 10, 21 * 10 * 2, 2)
    assert (line["first"], line["last"]) == ("2026-12-11", THU)
    assert line["gaps"] == line["new"] == [] and line["widest"]["apart"] < 1e-6 and told.sent == []
    assert price_check.summary(line).endswith("2 dividends; no disagreement") and "by_session" not in line
    assert [r["at"] for r in price_check.records(lab.paths.reports / "ops" / price_check.FILE)] == [line["at"]]


@pytest.mark.parametrize("what", ["open", "close"])
def test_a_planted_wrong_price_is_named_with_both_figures(two, what):
    _, _, told = two
    right = float(store.load("TLT").loc[WED, what])
    change("TLT", WED, **{what: right * 1.01})
    line = night(two)
    assert [(g["fund"], g["day"], g["what"]) for g in line["gaps"]] == [("TLT", WED, what)]
    (level, title, body), = told.sent
    assert level == "WARNING" and title == "The two price sources disagree"
    assert f"TLT's {what} on 23 Dec differs between the two price sources: {right * 1.01:,.2f} in the lab's file, " \
           f"{right:,.2f} at Alpaca (1.0% apart)." in body
    assert "no bot reads Alpaca's" in body


@pytest.mark.parametrize("apart, flagged", [(0.0024, False), (0.0026, True), (-0.0024, False), (-0.0026, True)])
def test_the_level_is_a_quarter_of_a_percent(two, apart, flagged):
    change("SPY", THU, close=float(store.load("SPY").loc[THU, "close"]) * (1 + apart))
    line = night(two)
    assert bool(line["gaps"]) is flagged
    assert line["widest"]["fund"] == "SPY" and line["over_a_tenth"] == 1       # either way it is in the figures


def test_a_disagreement_is_told_on_its_first_night_only(two):
    _, _, told = two
    change("IEF", WED, close=1.0)
    first, second = night(two), night(two, NIGHT + pd.Timedelta(days=1))
    assert len(first["new"]) == 1 and len(told.sent) == 1
    assert len(second["gaps"]) == 1 and second["new"] == []                    # still on record, not told again
    change("XLE", WED, open=1.0)
    third = night(two, NIGHT + pd.Timedelta(days=2))
    assert [g["fund"] for g in third["new"]] == ["XLE"] and len(told.sent) == 2 and "IEF" not in told.sent[1][2]


def test_a_day_the_labs_file_lost_is_named_and_so_is_one_alpaca_lost(two):
    _, other, told = two
    drop("XLF", WED)
    other.frames["GLD"].loc[THU, "close"] = np.nan
    night(two)
    assert "The lab's file has no price of XLF for 23 Dec; Alpaca has." in told.sent[0][2]
    assert "Alpaca has no price of GLD for 24 Dec; the lab's file has." in told.sent[0][2]


def test_a_day_half_there_is_a_missing_day(two):
    """2026-12-23: the files held a row for the 22nd with no prices in it."""
    change("XLF", WED, close=np.nan)
    assert [(g["what"], g["ours"]) for g in night(two)["gaps"]] == [("prices", None)]


def test_a_day_every_fund_lost_is_one_line(two):
    for f in store.UNIVERSE:
        drop(f, WED)
    night(two)
    lines = two[2].sent[0][2].splitlines()
    assert lines[0] == "The lab's file has no price of SPY, QQQ, IWM and 18 more for 23 Dec; Alpaca has." and len(lines) == 2


def test_a_bad_open_of_many_funds_is_one_line_with_the_worst(two):
    for f, x in (("SPY", 1.01), ("QQQ", 1.03), ("IWM", 1.02)):
        change(f, THU, open=float(store.load(f).loc[THU, "open"]) * x)
    text = price_check.words(night(two)["gaps"])
    assert len(text) == 1 and text[0].startswith("The opens of SPY, QQQ and IWM on 24 Dec differ") and "QQQ's most" in text[0]


def test_a_file_nobody_can_read_is_named(two):
    store._path("EEM").write_text("not a price file")
    gaps = night(two)["gaps"]
    assert {g["fund"] for g in gaps} == {"EEM"} and len(gaps) == 10


# ------------------------------------------------------------------------------------------------- dividends
def test_a_dividend_the_labs_file_lacks_is_named_though_it_is_paid_weeks_later(two):
    """SPY's dividend of 18 December 2026 came into the lab's file a day late. Alpaca lists it by its payment date."""
    _, _, told = two
    change("SPY", WED, dividend=0.0)
    line = night(two)
    assert [(g["fund"], g["what"], g["ours"]) for g in line["gaps"]] == [("SPY", "dividend", None)]
    assert "SPY's dividend on 23 Dec differs between the two price sources: none in the lab's file, $1.900 at Alpaca." \
        in told.sent[0][2]


def test_a_dividend_of_another_size_is_named_and_a_rounding_is_not(two):
    change("SPY", WED, dividend=1.9004)
    assert night(two)["gaps"] == []
    change("SPY", WED, dividend=1.8)
    assert [(g["ours"], round(g["theirs"], 3)) for g in night(two)["gaps"]] == [(1.8, 1.9)]


def test_one_only_the_labs_file_has_is_given_a_night(two):
    change("QQQ", THU, dividend=0.7)
    assert night(two)["gaps"] == []
    later = night(two, pd.Timestamp("2026-12-28 21:30", tz="America/Los_Angeles"))
    assert [(g["fund"], g["day"], g["theirs"]) for g in later["gaps"]] == [("QQQ", THU, None)]


def test_a_dividend_nobody_can_read_counts_as_none(two):
    change("SPY", WED, dividend=np.nan)
    assert [(g["fund"], g["what"]) for g in night(two)["gaps"]] == [("SPY", "dividend")]


# ------------------------------------------------------------------------------------------------- which sessions
@pytest.mark.parametrize("now, last", [("2026-12-24 13:29", WED), ("2026-12-24 13:30", THU), ("2026-12-28 09:00", THU),
                                       ("2026-12-28 16:29", THU), ("2026-12-28 16:30", MON), ("2026-12-27 00:30", THU)])
def test_only_finished_sessions_are_compared(now, last):
    days = price_check.finished(ny(now))
    assert len(days) == 10 and f"{days[-1]:%Y-%m-%d}" == last and all(cal.is_session(d) for d in days)


# ------------------------------------------------------------------------------------------------- when it fails
def test_a_source_that_does_not_answer_is_recorded_and_told_after_three_nights(two):
    lab, other, told = two  # noqa: F811
    other.down = "network error talking to Alpaca's data API: ConnectionError"
    for n in range(5):
        line = night(two, NIGHT + pd.Timedelta(days=n))
        assert line["error"].endswith("ConnectionError") and "gaps" not in line
        assert len(told.sent) == (0 if n < 2 else 1)
    assert told.sent[0][1] == "The fund prices have not been checked for 3 nights"
    other.down = None
    assert "error" not in night(two, NIGHT + pd.Timedelta(days=5)) and len(told.sent) == 1
    nights = price_check.records(lab.paths.reports / "ops" / price_check.FILE)
    assert len(nights) == 6 and price_check.lost(nights) == 0


def test_it_stops_asking_when_its_time_is_over(two, monkeypatch):
    """After a failed request the feed asks for every fund by itself, and each would wait through its own retries."""
    _, other, _ = two
    clock = [0.0]
    monkeypatch.setattr(price_check.time, "monotonic", lambda: clock[0])

    def slow(path, params):
        clock[0] += 50.0
        other.calls.append(path)
        raise minute.MinuteDataError("no connection")
    line = price_check.nightly(two[0].paths, now=NIGHT, get=slow, notifier=two[2])
    assert "no connection" in line["error"] and len(other.calls) == 3          # 50, 100, 150 seconds: over the limit


def test_a_fault_of_its_own_is_recorded_not_raised(two, monkeypatch):
    monkeypatch.setattr(price_check, "compare", lambda *a, **k: 1 / 0)
    assert night(two)["error"].startswith("ZeroDivisionError")


def test_a_line_nobody_can_read_does_not_hide_the_others(two):
    lab, _, told = two  # noqa: F811
    change("IEF", WED, close=1.0)
    night(two)
    path = lab.paths.reports / "ops" / price_check.FILE
    path.write_text(path.read_text() + "{half a li\n[]\n{}\n")
    night(two, NIGHT + pd.Timedelta(days=1))
    assert len(price_check.records(path)) == 2 and len(told.sent) == 1


# ------------------------------------------------------------------------------------------------- a flag, nothing else
def test_the_stored_prices_are_left_as_they_were(two):
    lab, _, _ = two  # noqa: F811
    change("IEF", WED, close=1.0)
    files = {p: p.read_bytes() for p in config.CACHE.rglob("*") if p.is_file()}
    night(two)
    assert {p: p.read_bytes() for p in config.CACHE.rglob("*") if p.is_file()} == files
    text = (lab.paths.reports / "ops" / price_check.FILE).read_text()
    assert len(re.findall(r'"theirs": [0-9.]+', text)) == 2                    # the one disagreement, under gaps and new


def test_no_bot_reads_from_it():
    """Row 4 of the review: no bot reads from the second source. Only the message and the nightly job know its name."""
    package = Path(price_check.__file__).resolve().parents[1]
    users = {p.relative_to(package).as_posix() for p in package.rglob("*.py")
             if re.search(r"price_check|price-check", p.read_text(encoding="utf-8"))}
    assert users == {"data/price_check.py", "cli.py", "backup.py", "reports/brief.py"}


# ------------------------------------------------------------------------------------------------- the nightly job
def _records(root: Path) -> None:
    import sqlite3
    for name in ("var/lab.db", "var/paper.db", "var/stockbot/state.db"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(root / name) as con:
            con.execute("CREATE TABLE IF NOT EXISTS t(x INTEGER)")


def test_the_nightly_job_runs_it_after_the_copy(lab, tmp_path, monkeypatch):  # noqa: F811
    _records(config.ROOT)
    seen = []

    def check(root):
        seen.append((root, (tmp_path / "dest").exists() and len(list((tmp_path / "dest").glob("2*/manifest.json")))))
        return "all is well"
    monkeypatch.setattr(backup, "price_check", check)
    assert backup.main(["--dest", str(tmp_path / "dest"), "--no-mirror"]) == 0
    assert seen == [(config.ROOT, 1)]
    copied, compared = (config.ROOT / "var/logs/backup.log").read_text().splitlines()
    assert " OK " in copied and compared.endswith("PRICES all is well")


def test_a_backup_of_another_folder_does_not_run_it(lab, tmp_path, monkeypatch):  # noqa: F811
    other = tmp_path / "other"
    _records(other)
    monkeypatch.setattr(backup, "price_check", lambda root: pytest.fail("not the lab's own daily run"))
    assert backup.main(["--root", str(other), "--dest", str(tmp_path / "dest"), "--no-mirror"]) == 0


def test_a_failed_backup_still_compares_and_still_fails(lab, tmp_path, monkeypatch):  # noqa: F811
    told = []
    monkeypatch.setattr(backup, "_warn", lambda title, body: told.append(title))
    monkeypatch.setattr(backup, "price_check", lambda root: "all is well")
    assert backup.main(["--dest", str(tmp_path / "dest"), "--no-mirror"]) == 1        # no ledger is there
    assert told == ["Backup failed"] and "PRICES all is well" in (config.ROOT / "var/logs/backup.log").read_text()


def test_whatever_happens_to_it_the_backup_stands(lab, tmp_path, monkeypatch):  # noqa: F811
    """A price check that hangs is ended, one that breaks is a line in the log, and neither changes the exit code."""
    _records(config.ROOT)
    real = subprocess.run

    def instead(code):
        def run(cmd, **kw):
            return real([sys.executable, "-c", code], **kw) if "price-check" in cmd else real(cmd, **kw)
        return run
    monkeypatch.setattr(backup, "PRICE_CHECK_SECONDS", 1)
    monkeypatch.setattr(backup.subprocess, "run", instead("import time; time.sleep(60)"))
    t0 = time.monotonic()
    assert backup.main(["--dest", str(tmp_path / "a"), "--no-mirror"]) == 0 and time.monotonic() - t0 < 8
    monkeypatch.setattr(backup, "PRICE_CHECK_SECONDS", 60)
    monkeypatch.setattr(backup.subprocess, "run", instead("raise SystemError('broken')"))
    assert backup.main(["--dest", str(tmp_path / "b"), "--no-mirror"]) == 0
    lines = [x for x in (config.ROOT / "var/logs/backup.log").read_text().splitlines() if " PRICES " in x]
    assert lines[0].endswith("the price check was ended after 1 seconds") and lines[1].endswith("SystemError: broken")


def test_the_job_starts_the_real_command(lab):  # noqa: F811
    """In a home without keys the command says so, in one line, and records the night."""
    write_cache(symbols=tuple(store.UNIVERSE), start="2026-10-01")
    (config.ROOT / "qlab").symlink_to(Path(price_check.__file__).resolve().parents[1])
    said = backup.price_check(config.ROOT)
    assert said.startswith("the fund prices were not compared with Alpaca's: ") and "keys are not stored" in said
    assert len(price_check.records(lab.paths.reports / "ops" / price_check.FILE)) == 1


# ------------------------------------------------------------------------------------------------- the daily message
def look(lab, at, told):  # noqa: F811
    return brief.Look(lab.paths, pd.Timestamp(MON), ny(at), pd.Timestamp(told, tz="UTC"), True, None)


def test_the_daily_message_says_it_once(two):
    lab, _, _ = two  # noqa: F811
    change("TLT", WED, close=1.0)
    night(two)
    said = [i.text for i in brief._price_sources(look(lab, f"{MON} 08:46", f"{THU} 21:26"))]
    assert len(said) == 1 and said[0].startswith("TLT's close on 23 Dec differs")
    night(two, NIGHT + pd.Timedelta(days=1))
    assert brief._price_sources(look(lab, f"{MON} 16:26", f"{MON} 13:46")) == []


def test_the_daily_message_says_so_while_the_check_does_not_run(two):
    lab, other, _ = two  # noqa: F811
    other.down = "no connection"
    for n in range(3):
        assert brief._price_sources(look(lab, f"{MON} 16:26", f"{MON} 13:46")) == []
        night(two, NIGHT + pd.Timedelta(days=n))
    said = [i.text for i in brief._price_sources(look(lab, f"{MON} 16:26", f"{MON} 13:46"))]
    assert said == ["The fund prices have not been compared with the second source for 3 nights."]


# ------------------------------------------------------------------------------------------------- no more VIX download
def test_the_nightly_download_no_longer_asks_cboe(lab, monkeypatch):  # noqa: F811
    """The VIX file's licence is unclear and no bot uses it. The stored file stays, for old research, and gets no new day."""
    write_cache(symbols=tuple(store.UNIVERSE), start="2026-10-01", end=THU)
    vix, asked = store._path("VIX").read_bytes(), []
    monkeypatch.setattr(sources, "yahoo_daily", lambda s, **k: asked.append(s) or store.load(s))
    monkeypatch.setattr(sources, "fred_series", lambda s: asked.append(s) or pd.Series([4.0], index=[pd.Timestamp(THU)], name=s))
    monkeypatch.setattr(sources, "_curl", lambda url, **k: pytest.fail(f"a download of {url}"))
    monkeypatch.setattr(store, "_now", lambda: ny(f"{THU} 18:00"))
    done = store.refresh(None, verbose=False)
    assert asked == [*store.UNIVERSE, "^IRX", "DTB3"] and "VIX" not in done and store._path("VIX").read_bytes() == vix
    assert not hasattr(sources, "cboe_vix")


def test_the_bots_do_not_need_a_vix_close(lab):  # noqa: F811
    """The panel's VIX is simply unknown after the file's last day, and both fund bots decide the same without it."""
    from qlab.data.panel import build_panel
    from qlab.strategies import incubator

    write_cache(start="2024-01-02")
    rules = [incubator.make("rebalance_flow", {"stock": "SPY", "bond": "IEF", "window": 5, "threshold": 0.0, "lag": 0}),
             incubator.make("month_end_window", {"symbol": "TLT", "window": 3})]
    before = [r.weights(build_panel(sorted(r.symbols))) for r in rules]
    vix = store.load("VIX")
    vix[vix.index <= THU].to_csv(store._path("VIX"), compression="gzip")
    panel = build_panel(["IEF", "SPY", "TLT"])
    assert np.isnan(panel.aux["VIX"].loc[MON]) and np.isfinite(panel.aux["VIX"].loc[THU])
    for r, old in zip(rules, before):
        for a, b in zip(old, r.weights(build_panel(sorted(r.symbols)))):
            pd.testing.assert_frame_equal(a, b)


def test_the_record_is_kept_by_the_backup():
    """reports/ops is in the archive, so the figures of agreement are too."""
    assert "reports/ops" in backup.EXTRAS and price_check.FILE.endswith(".jsonl")
