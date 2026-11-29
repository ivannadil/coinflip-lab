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


def test_only_the_stock_data_host_is_ever_called(sandbox):
    with pytest.raises(minute.MinuteDataError, match="outside"):
        minute._get("/v2/orders", {})
    assert minute.DATA_HOST == "https://data.alpaca.markets"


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

    def get(self, url, params=None, headers=None, timeout=None):
        self.calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {})})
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
