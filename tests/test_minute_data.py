"""The minute-bar downloader (qlab/data/minute.py). Everything here is offline: the data API
is replaced by a fake, and the real .env file is never read."""
from __future__ import annotations

import json

import pandas as pd
import pytest

from qlab.data import minute

FAKE_KEY, FAKE_SECRET = "PKTESTKEY000000000001", "fake-secret-value-do-not-leak"


def bar(ts: str, price: float = 100.0, volume: int = 10) -> dict:
    return {"t": ts, "o": price, "h": price + 0.1, "l": price - 0.1, "c": price, "v": volume, "n": 1, "vw": price}


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    """Point the module at an empty folder and give it fake keys."""
    monkeypatch.setattr(minute, "MINUTE_DIR", tmp_path / "minute")
    monkeypatch.setattr(minute, "MANIFEST", tmp_path / "minute" / "manifest.json")
    monkeypatch.setattr(minute, "_env_file_values", lambda path: {})
    monkeypatch.setenv(minute.KEY_ENV, FAKE_KEY)
    monkeypatch.setenv(minute.SECRET_ENV, FAKE_SECRET)
    monkeypatch.setattr(minute._throttle, "gap", 0.0)
    monkeypatch.setattr(minute, "_market_open_now", lambda: False)      # tests must not depend on the clock
    return tmp_path


def test_keys_must_exist_and_must_be_paper_keys(monkeypatch):
    monkeypatch.setattr(minute, "_env_file_values", lambda path: {})
    monkeypatch.delenv(minute.KEY_ENV, raising=False)
    monkeypatch.delenv(minute.SECRET_ENV, raising=False)
    with pytest.raises(minute.MinuteDataError, match="not stored"):
        minute._credentials()
    monkeypatch.setenv(minute.KEY_ENV, "AKLIVEKEY0000000000001")        # a live-style key id
    monkeypatch.setenv(minute.SECRET_ENV, FAKE_SECRET)
    with pytest.raises(minute.MinuteDataError, match="not a paper key"):
        minute._credentials()
    monkeypatch.setattr(minute, "_env_file_values", lambda path: {minute.KEY_ENV: FAKE_KEY, minute.SECRET_ENV: "s"})
    monkeypatch.delenv(minute.KEY_ENV)
    monkeypatch.delenv(minute.SECRET_ENV)
    assert minute._credentials() == (FAKE_KEY, "s")                     # falls back to the .env values


def test_only_stock_bars_and_quotes_on_the_data_host_can_be_asked_for(sandbox):
    for path in ("/v2/orders", "/v2/stocks/../../v1beta1/news", "/v2/stocks/SPY/trades", "/v2/stocks/spy/bars",
                 "/v2/stocks/SPY/bars/../../x", "/v2/stocks//bars", "/v1/corporate-actions/../../v2/orders",
                 "/v1/corporate-actions/announcements", "/v1beta1/corporate-actions"):
        with pytest.raises(minute.MinuteDataError, match="outside"):
            minute._get(path, {})
    # since 2026-11-29 two more paths, both for the stock bot (docs/STOCK-BOT.md): the multi-symbol bars and the
    # market-data corporate-actions endpoint; checked without a request
    assert minute._PATH.fullmatch("/v1/corporate-actions") and minute._PATH.fullmatch("/v2/stocks/bars")
    for path in ("/v2/stocks/bars", "/v1/corporate-actions"):           # every listed symbol must look like a ticker
        for bad in ({}, {"symbols": ""}, {"symbols": "AAPL,../x"}, {"symbols": "AAPL,,MSFT"}, {"symbols": "aapl"}):
            with pytest.raises(minute.MinuteDataError):
                minute._get(path, bad)
    assert minute.DATA_HOST == "https://data.alpaca.markets"


def test_a_symbol_must_look_like_a_ticker(sandbox):
    for bad in ("../daily", "SPY/../X", "", "spy", "S P", "TOOLONGTICKER", None):
        with pytest.raises(minute.MinuteDataError, match="not a ticker"):
            minute._symbol(bad)
        with pytest.raises(minute.MinuteDataError):
            minute._year_path(bad, 2024)
    assert minute._symbol("BRK.B") == "BRK.B" and minute._symbol("SPY") == "SPY"
    with pytest.raises(minute.MinuteDataError, match="not a ticker"):
        minute.load("../daily")
    with pytest.raises(minute.MinuteDataError, match="not a ticker"):
        minute.fetch("../x", "2024-01-02", "2024-01-02")


def test_a_redirect_is_refused_so_the_keys_cannot_travel(sandbox):
    session = FakeSession([FakeResponse(302, {"message": "moved"})])
    with pytest.raises(minute.MinuteDataError, match="redirect") as err:
        minute._get("/v2/stocks/SPY/bars", {}, session)
    assert session.calls[0]["allow_redirects"] is False and len(session.calls) == 1
    assert FAKE_KEY not in str(err.value) and FAKE_SECRET not in str(err.value)


def test_a_strange_answer_is_refused_cleanly(sandbox):
    with pytest.raises(minute.MinuteDataError, match="not JSON"):
        minute._get("/v2/stocks/SPY/bars", {}, FakeSession([FakeResponse(200, ValueError("no json"))]))
    with pytest.raises(minute.MinuteDataError, match="unexpected body"):
        minute._get("/v2/stocks/SPY/bars", {}, FakeSession([FakeResponse(200, ["a", "list"])]))
    with pytest.raises(minute.MinuteDataError, match="HTTP 400"):
        minute._get("/v2/stocks/SPY/bars", {}, FakeSession([FakeResponse(400, ["a", "list"])]))


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def get(self, url, params=None, headers=None, timeout=None, allow_redirects=True):
        self.calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {}),
                           "allow_redirects": allow_redirects})
        return self.responses.pop(0)


def test_an_error_names_the_status_and_never_the_keys(sandbox):
    session = FakeSession([FakeResponse(403, {"message": "forbidden for this plan"})])
    with pytest.raises(minute.MinuteDataError) as err:
        minute._get("/v2/stocks/SPY/bars", {"timeframe": "1Min"}, session)
    text = str(err.value)
    assert "403" in text and "forbidden for this plan" in text
    assert FAKE_KEY not in text and FAKE_SECRET not in text
    assert session.calls[0]["url"] == "https://data.alpaca.markets/v2/stocks/SPY/bars"
    assert session.calls[0]["headers"]["APCA-API-KEY-ID"] == FAKE_KEY    # sent to the data host only


def test_a_busy_answer_is_retried(sandbox, monkeypatch):
    monkeypatch.setattr(minute.time, "sleep", lambda s: None)
    session = FakeSession([FakeResponse(429, {"message": "slow down"}), FakeResponse(200, {"bars": [bar("2024-01-02T14:30:00Z")]})])
    assert minute._get("/v2/stocks/SPY/bars", {}, session)["bars"][0]["o"] == 100.0
    assert len(session.calls) == 2


def test_only_the_regular_session_is_kept():
    df = pd.DataFrame([bar("2024-01-02T14:29:00Z"),    # 09:29 New York: before the open
                       bar("2024-01-02T14:30:00Z"),    # 09:30
                       bar("2024-01-02T20:59:00Z"),    # 15:59
                       bar("2024-01-02T21:00:00Z"),    # 16:00, the closing print
                       bar("2024-01-02T21:01:00Z"),    # 16:01: after hours
                       bar("2024-07-01T13:30:00Z"),    # summer time: 09:30 New York is 13:30 UTC
                       bar("2024-07-01T13:29:00Z")])
    kept = list(minute._regular_session(df)["t"])
    assert kept == ["2024-01-02T14:30:00Z", "2024-01-02T20:59:00Z", "2024-01-02T21:00:00Z", "2024-07-01T13:30:00Z"]


def test_fetch_follows_pages_and_drops_duplicates(sandbox, monkeypatch):
    pages = [{"bars": [bar("2024-01-02T14:30:00Z", 100), bar("2024-01-02T14:31:00Z", 101)], "next_page_token": "abc"},
             {"bars": [bar("2024-01-02T14:31:00Z", 101), bar("2024-01-02T14:32:00Z", 102)], "next_page_token": None}]
    seen = []

    def fake_get(path, params, session=None):
        seen.append(dict(params))
        return pages[len(seen) - 1]

    monkeypatch.setattr(minute, "_get", fake_get)
    df = minute.fetch("SPY", "2024-01-02", "2024-01-02")
    assert list(df["t"]) == ["2024-01-02T14:30:00Z", "2024-01-02T14:31:00Z", "2024-01-02T14:32:00Z"]
    assert list(df.columns) == minute.COLUMNS
    assert "page_token" not in seen[0] and seen[1]["page_token"] == "abc"
    assert seen[0]["feed"] == "sip" and seen[0]["adjustment"] == "raw" and seen[0]["timeframe"] == "1Min"
    assert seen[0]["start"] == "2024-01-02T00:00:00Z" and seen[0]["end"] == "2024-01-03T00:00:00Z"


def test_fetch_never_asks_for_the_last_quarter_hour(sandbox, monkeypatch):
    asked = {}
    monkeypatch.setattr(minute, "_get", lambda path, params, session=None: asked.update(params) or {"bars": []})
    out = minute.fetch("SPY", "2024-01-02")                              # no end date: up to "now"
    newest = pd.Timestamp(asked["end"])
    assert pd.Timestamp.now(tz="UTC") - newest >= pd.Timedelta(minutes=minute.SIP_DELAY_MINUTES - 1)
    assert out.empty and list(out.columns) == minute.COLUMNS


def test_download_keeps_finished_years_and_refreshes_the_current_one(sandbox, monkeypatch):
    this_year = minute._latest_allowed().year
    calls = []

    def fake_fetch(symbol, start, end=None, feed="sip"):
        calls.append((symbol, start, end))
        year = pd.Timestamp(start).year
        return pd.DataFrame([bar(f"{year}-03-01T14:30:00Z", 100 + len(calls))])[minute.COLUMNS]

    monkeypatch.setattr(minute, "fetch", fake_fetch)
    first = f"{this_year - 1}-01-01"
    assert minute.download(["SPY"], start=first, verbose=False) == {"SPY": 2}
    assert calls == [("SPY", first, f"{this_year - 1}-12-31"), ("SPY", f"{this_year}-01-01", None)]
    manifest = json.loads(minute.MANIFEST.read_text())
    assert manifest[f"SPY/{this_year - 1}"]["complete_year"] is True and manifest[f"SPY/{this_year}"]["complete_year"] is False
    assert manifest[f"SPY/{this_year - 1}"]["adjustment"] == "raw" and manifest[f"SPY/{this_year - 1}"]["feed"] == "sip"
    calls.clear()
    assert minute.download(["SPY"], start=first, verbose=False) == {"SPY": 2}
    assert calls == [("SPY", f"{this_year}-01-01", None)]               # the finished year is not fetched again
    text = minute.MANIFEST.read_text()
    assert FAKE_KEY not in text and FAKE_SECRET not in text


def test_load_returns_new_york_time_and_respects_the_dates(sandbox):
    folder = minute.MINUTE_DIR / "SPY"
    folder.mkdir(parents=True)
    pd.DataFrame([bar("2024-01-02T14:30:00Z", 100), bar("2024-01-03T14:30:00Z", 101)])[minute.COLUMNS].to_csv(
        folder / "2024.csv.gz", index=False, compression="gzip")
    pd.DataFrame([bar("2025-01-02T14:30:00Z", 102)])[minute.COLUMNS].to_csv(folder / "2025.csv.gz", index=False, compression="gzip")
    df = minute.load("SPY")
    assert len(df) == 3 and str(df.index.tz) == "America/New_York"
    assert df.index[0] == pd.Timestamp("2024-01-02 09:30", tz="America/New_York")
    assert list(minute.load("SPY", start="2024-01-03", end="2024-12-31")["o"]) == [101.0]
    assert list(minute.load("SPY", end="2024-01-02")["o"]) == [100.0]
    with pytest.raises(FileNotFoundError):
        minute.load("QQQ")


def test_a_year_fetched_from_a_late_start_or_returned_empty_is_fetched_again(sandbox, monkeypatch):
    monkeypatch.setattr(minute, "_market_open_now", lambda: False)
    this_year = minute._latest_allowed().year
    past = this_year - 1
    calls = []

    def fake_fetch(symbol, start, end=None, feed="sip"):
        calls.append(start)
        if len(calls) == 3:                                             # the third call comes back empty
            return pd.DataFrame(columns=minute.COLUMNS)
        return pd.DataFrame([bar(f"{pd.Timestamp(start).year}-06-03T14:30:00Z")])[minute.COLUMNS]

    monkeypatch.setattr(minute, "fetch", fake_fetch)
    minute.download(["SPY"], start=f"{past}-06-03", verbose=False)        # a late start: the past year is partial
    manifest = json.loads(minute.MANIFEST.read_text())
    assert manifest[f"SPY/{past}"]["complete_year"] is False
    minute.download(["SPY"], start=f"{past}-01-01", verbose=False)        # asked again from January: fetched again
    assert calls[2] == f"{past}-01-01"
    manifest = json.loads(minute.MANIFEST.read_text())
    assert manifest[f"SPY/{past}"]["rows"] == 0 and manifest[f"SPY/{past}"]["complete_year"] is False   # empty: not finished
    calls.clear()
    minute.download(["SPY"], start=f"{past}-01-01", verbose=False)
    assert calls[0] == f"{past}-01-01"                                    # so it is asked for once more
    assert json.loads(minute.MANIFEST.read_text())[f"SPY/{past}"]["complete_year"] is True
    assert not minute.MANIFEST.with_suffix(".json.tmp").exists()


def test_nothing_is_downloaded_while_the_market_is_open(sandbox, monkeypatch):
    monkeypatch.setattr(minute, "_market_open_now", lambda: True)
    monkeypatch.setattr(minute, "fetch", lambda *a, **k: pytest.fail("fetch must not be called"))
    with pytest.raises(minute.MinuteDataError, match="market is open"):
        minute.download(["SPY"], verbose=False)


def test_market_open_now_follows_the_calendar(monkeypatch):
    class Clock(pd.Timestamp):
        pass

    def at(text):
        monkeypatch.setattr(minute.pd.Timestamp, "now", classmethod(lambda cls, tz=None: pd.Timestamp(text, tz=tz)))
        return minute._market_open_now()

    assert at("2026-11-25 10:00") is True          # a Wednesday session
    assert at("2026-11-25 09:29") is False
    assert at("2026-11-25 16:19") is True and at("2026-11-25 16:21") is False
    assert at("2026-11-26 11:00") is False         # Thanksgiving
    assert at("2026-11-27 13:10") is True and at("2026-11-27 13:30") is False   # early close at 13:00
    assert at("2026-11-28 11:00") is False         # Saturday


def test_the_same_data_gives_the_same_file(sandbox, monkeypatch):
    monkeypatch.setattr(minute, "_market_open_now", lambda: False)
    this_year = minute._latest_allowed().year
    monkeypatch.setattr(minute, "fetch", lambda symbol, start, end=None, feed="sip":
                        pd.DataFrame([bar(f"{this_year}-03-02T14:30:00Z")])[minute.COLUMNS])
    minute.download(["SPY"], start=f"{this_year}-01-01", verbose=False)
    first = json.loads(minute.MANIFEST.read_text())[f"SPY/{this_year}"]["sha256"]
    import time as _time
    _time.sleep(1.1)
    minute.download(["SPY"], start=f"{this_year}-01-01", verbose=False)
    assert json.loads(minute.MANIFEST.read_text())[f"SPY/{this_year}"]["sha256"] == first


def _store_minutes(folder, year, rows):
    folder.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows)[minute.COLUMNS].to_csv(folder / f"{year}.csv.gz", index=False, compression="gzip")


def test_check_puts_the_daily_bars_back_on_the_raw_scale_before_comparing(sandbox, monkeypatch):
    """Raw minute prices 200, 200, then 100, 100 after a 2-for-1 split. The daily file is
    split-adjusted (100 throughout) and records the split. The check must agree, not complain."""
    days = ["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-05"]
    raw = [200.0, 200.0, 100.0, 100.0]
    rows = []
    for d, price in zip(days, raw):
        for k in range(390):
            ts = (pd.Timestamp(f"{d} 09:30", tz="America/New_York") + pd.Timedelta(minutes=k)).tz_convert("UTC")
            rows.append({"t": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "o": price, "h": price, "l": price, "c": price,
                         "v": 100, "n": 1, "vw": price})
    _store_minutes(minute.MINUTE_DIR / "SPLT", 2024, rows)
    index = pd.DatetimeIndex(days)
    daily = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0, "adj_close": 100.0,
                          "volume": [78000.0, 78000.0, 39000.0, 39000.0], "dividend": 0.0,
                          "split": [0.0, 0.0, 2.0, 0.0]}, index=index)
    from qlab.data import store
    monkeypatch.setattr(store, "load", lambda name: daily)
    out = minute.check("SPLT", expected_start="2024-01-02")
    assert out["ok"] is True and out["sessions"] == 4 and out["sessions_with_no_bars"] == 0
    assert out["share_of_days_within_10bps"]["close"] == 1.0 and out["share_of_days_within_10bps"]["open"] == 1.0
    assert out["splits_since_start"] == {"2024-01-04": 2.0}
    assert out["volume_vs_daily_median"] == pytest.approx(1.0)
    wrong = daily.assign(split=0.0)                                       # the same file without the split record
    monkeypatch.setattr(store, "load", lambda name: wrong)
    bad = minute.check("SPLT", expected_start="2024-01-02")
    assert bad["ok"] is False and bad["share_of_days_within_10bps"]["close"] == 0.5


def test_check_sees_a_missing_first_stretch_and_thin_days(sandbox, monkeypatch):
    days = ["2024-01-03", "2024-01-04"]                                  # 2024-01-02 was never stored
    rows = []
    for d in days:
        for k in range(390 if d == "2024-01-03" else 100):               # the second day has 100 of 390 minutes
            ts = (pd.Timestamp(f"{d} 09:30", tz="America/New_York") + pd.Timedelta(minutes=k)).tz_convert("UTC")
            rows.append({"t": ts.strftime("%Y-%m-%dT%H:%M:%SZ"), "o": 50.0, "h": 50.0, "l": 50.0, "c": 50.0, "v": 10, "n": 1, "vw": 50.0})
    _store_minutes(minute.MINUTE_DIR / "THIN", 2024, rows)
    index = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-04"])
    daily = pd.DataFrame({"open": 50.0, "high": 50.0, "low": 50.0, "close": 50.0, "adj_close": 50.0, "volume": 3900.0,
                          "dividend": 0.0, "split": 0.0}, index=index)
    from qlab.data import store
    monkeypatch.setattr(store, "load", lambda name: daily)
    out = minute.check("THIN", expected_start="2024-01-02")
    assert out["sessions"] == 3 and out["sessions_with_no_bars"] == 1 and out["ok"] is False
    assert out["share_of_expected_minutes"] == pytest.approx(490 / 1170)


def test_the_news_headlines_are_the_only_other_path_and_name_real_tickers():
    """2026-11-30: the owner's yes to add the news filter opened Alpaca's news headlines (market data, data host); the
    trading endpoints stay refused and every listed symbol must look like a ticker."""
    assert minute._PATH.fullmatch("/v1beta1/news")
    for bad in ("/v1beta1/news/../../v2/orders", "/v1beta1/news/streams", "/v1beta1/newsx", "/v2/orders",
                "/v2/account", "/v2/positions", "/v1beta1/screener/stocks/movers"):
        assert not minute._PATH.fullmatch(bad), bad
        with pytest.raises(minute.MinuteDataError, match="outside"):
            minute._get(bad, {"symbols": "AAPL"})
    for bad in ({}, {"symbols": ""}, {"symbols": "AAPL,../x"}, {"symbols": "aapl"}):
        with pytest.raises(minute.MinuteDataError):
            minute._get("/v1beta1/news", bad)
