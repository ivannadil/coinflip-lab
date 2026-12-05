"""Spec tests for the data fence's options additions (research/drafts/options-1/SPEC.md section 13; the owner's yes in
research/drafts/options-1/APPROVED.md section 2, "Yes, allow it", 2026-12-04 20:31 Pacific).

What the yes covers: three Alpaca options MARKET-DATA paths on the data host, with every option symbol checked. What it
does not: any trading endpoint (orders, positions, exercise, account, the trading host's contract list), any other
options path, any way around the fence. Written blind, from the SPEC and APPROVED.md only.

Offline: the keys are fake (the real .env is never read), the throttle never sleeps, a fake HTTP session answers every
request that passes the fence, and any real HTTP call fails the test. A refused path must raise before any request.
"""
from __future__ import annotations

import pytest

from qlab.data import minute

FAKE_KEY, FAKE_SECRET = "PKTESTKEY000000000009", "fake-secret-that-must-never-show"
OCC = "SPY261218P00728000"
DATA = "https://data.alpaca.markets"


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, *responses):
        self.responses, self.calls = list(responses) or [FakeResponse(200, {"ok": True})], []

    def get(self, url, params=None, headers=None, timeout=None, allow_redirects=True, **kw):
        self.calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {}),
                           "allow_redirects": allow_redirects})
        return self.responses.pop(0) if len(self.responses) > 1 else self.responses[0]


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    import requests

    def no_network(*a, **k):
        raise AssertionError("a test reached for the network")

    monkeypatch.setattr(requests, "get", no_network)
    monkeypatch.setattr(requests, "request", no_network)
    monkeypatch.setattr(requests.Session, "request", no_network)
    monkeypatch.setattr(minute, "_env_file_values", lambda path: {}, raising=False)   # never the real .env
    monkeypatch.setattr(minute, "_credentials", lambda: (FAKE_KEY, FAKE_SECRET))
    monkeypatch.setenv(minute.KEY_ENV, FAKE_KEY)
    monkeypatch.setenv(minute.SECRET_ENV, FAKE_SECRET)
    if getattr(minute, "_throttle", None) is not None:
        monkeypatch.setattr(minute._throttle, "gap", 0.0, raising=False)
    monkeypatch.setattr(minute.time, "sleep", lambda s: None)


def admitted(path, params):
    """The request passes the fence and reaches the data host, exactly once, with redirects off."""
    session = FakeSession()
    assert minute._get(path, dict(params), session) == {"ok": True}
    assert len(session.calls) == 1
    call = session.calls[0]
    assert call["url"] == DATA + path
    assert call["allow_redirects"] is False
    assert call["params"] == dict(params)
    return call


def refused(path, params):
    """The request is refused before any HTTP call (and before the keys are even read)."""
    session = FakeSession()
    with pytest.raises(minute.MinuteDataError):
        minute._get(path, dict(params), session)
    assert session.calls == []


# =====================================================================================================================
# the three new paths
# =====================================================================================================================
@pytest.mark.parametrize("path", ["/v1beta1/options/snapshots/SPY", "/v1beta1/options/snapshots/QQQ",
                                  "/v1beta1/options/snapshots/BRK.B", "/v1beta1/options/snapshots",
                                  "/v1beta1/options/trades"])
def test_the_three_option_paths_are_in_the_fence(path):
    assert minute._PATH.fullmatch(path)


def test_the_chain_request_passes():
    admitted("/v1beta1/options/snapshots/SPY",
             {"feed": "indicative", "type": "put", "expiration_date_gte": "2026-12-07",
              "expiration_date_lte": "2027-01-21", "strike_price_gte": 677.11, "strike_price_lte": 735.36,
              "limit": 1000})
    admitted("/v1beta1/options/snapshots/SPY", {})


@pytest.mark.parametrize("symbols", [OCC, f"{OCC},SPY261224P00725000",
                                     "SPY261224C00725000,QQQ261218P00500000,F270319P00012500,ABCDEF261231P00000001"])
@pytest.mark.parametrize("path", ["/v1beta1/options/snapshots", "/v1beta1/options/trades"])
def test_option_requests_by_symbol_pass_with_occ_symbols(path, symbols):
    admitted(path, {"symbols": symbols, "feed": "indicative"})


def test_the_keys_go_to_the_data_host_only_and_never_into_an_error():
    call = admitted("/v1beta1/options/trades", {"symbols": OCC, "start": "2026-12-11T20:40:00Z"})
    assert call["headers"].get("APCA-API-KEY-ID") == FAKE_KEY
    assert minute.DATA_HOST == DATA
    session = FakeSession(FakeResponse(302, {"message": "moved"}))
    with pytest.raises(minute.MinuteDataError, match="redirect") as err:
        minute._get("/v1beta1/options/snapshots/SPY", {"feed": "indicative"}, session)
    assert len(session.calls) == 1 and session.calls[0]["allow_redirects"] is False
    assert FAKE_KEY not in str(err.value) and FAKE_SECRET not in str(err.value)
    session = FakeSession(FakeResponse(403, {"message": "subscription does not permit querying recent OPRA data"}))
    with pytest.raises(minute.MinuteDataError) as err:
        minute._get("/v1beta1/options/snapshots", {"symbols": OCC}, session)
    assert "403" in str(err.value)
    assert FAKE_KEY not in str(err.value) and FAKE_SECRET not in str(err.value)


# =====================================================================================================================
# the chain path's ticker, and the option symbols
# =====================================================================================================================
@pytest.mark.parametrize("path", [
    "/v1beta1/options/snapshots/spy", "/v1beta1/options/snapshots/", "/v1beta1/options/snapshots/1SPY",
    "/v1beta1/options/snapshots/S P", "/v1beta1/options/snapshots/TOOLONGTICKER",
    f"/v1beta1/options/snapshots/{OCC}",                       # an option symbol is not a ticker
    "/v1beta1/options/snapshots/SPY/", "/v1beta1/options/snapshots/SPY/latest", "/v1beta1/options/snapshots//SPY",
    "/v1beta1/options/snapshots/..", "/v1beta1/options/snapshots/../../../v2/orders",
    "/v1beta1/options/snapshots/SPY/../../../v2/orders", "/v1beta1/options/snapshots/SPY?type=put",
    "/v1beta1/options/snapshots/SPY%2F..", "/v1beta1/options/snapshots/SPY@paper-api.alpaca.markets",
    "/v1beta1/options/snapshots/SPY\n", "/v1beta1/options/snapshots/latest",
])
def test_the_chain_paths_ticker_must_be_a_ticker(path):
    assert not minute._PATH.fullmatch(path)
    refused(path, {"feed": "indicative"})


MALFORMED = [
    "", "SPY", "AAPL", "spy261218P00728000", "SPY261218p00728000", "SPY261218X00728000", "SPY261218P0072800",
    "SPY261218P007280000", "SPYSPYS261218P00728000", "SPY1261218P00728000", "SPY 261218P00728000",
    " SPY261218P00728000", "SPY261218P00728000 ", "SPY261218P00728000\n", "SPY26121AP00728000", "SPY261218P0072800O",
    "../SPY261218P00728000", "SPY261218P00728000/../x", "SPY261218P００728000", "ＳPY261218P00728000",
    "SPY261218P00728000&x=1", "SPY261218P00728000%2C", "SPY261218P-0728000", "SPY261218P0072_000",
]


@pytest.mark.parametrize("bad", MALFORMED)
@pytest.mark.parametrize("path", ["/v1beta1/options/snapshots", "/v1beta1/options/trades"])
def test_a_malformed_option_symbol_is_refused(path, bad):
    refused(path, {"symbols": bad})
    refused(path, {"symbols": f"{OCC},{bad}"})                 # one bad symbol in a list is enough


@pytest.mark.parametrize("params", [{}, {"symbols": ""}, {"symbols": f"{OCC},"}, {"symbols": f",{OCC}"},
                                    {"symbols": f"{OCC},,SPY261224P00725000"}])
@pytest.mark.parametrize("path", ["/v1beta1/options/snapshots", "/v1beta1/options/trades"])
def test_the_symbol_paths_need_their_symbols(path, params):
    refused(path, params)


# =====================================================================================================================
# still refused: every trading path and host, and every other options path
# =====================================================================================================================
TRADING = [
    "/v2/options/contracts", f"/v2/options/contracts/{OCC}", "/v2/orders", "/v2/orders/abc-123",
    "/v2/positions", f"/v2/positions/{OCC}", f"/v2/positions/{OCC}/exercise", f"/v2/positions/{OCC}/do-not-exercise",
    "/v2/positions/SPY/exercise", "/v2/account", "/v2/account/activities", "/v2/account/activities/OPASN",
    "/v2/account/configurations", "/v2/assets", "/v2/watchlists", "/v2/calendar", "/v2/clock",
    "https://paper-api.alpaca.markets/v2/orders", "https://api.alpaca.markets/v2/orders",
    "https://paper-api.alpaca.markets/v1beta1/options/snapshots/SPY", "//paper-api.alpaca.markets/v2/orders",
    f"{DATA}/v1beta1/options/snapshots/SPY",                   # a full URL is refused even for the data host
]


@pytest.mark.parametrize("path", TRADING)
def test_every_trading_path_and_host_stays_refused(path):
    assert not minute._PATH.fullmatch(path)
    refused(path, {"symbols": OCC})
    refused(path, {})


OTHER_OPTIONS = [
    "/v1beta1/options/bars", "/v1beta1/options/quotes", "/v1beta1/options/quotes/latest",
    "/v1beta1/options/trades/latest", "/v1beta1/options/bars/latest", "/v1beta1/options/meta/exchanges",
    "/v1beta1/options/meta/conditions/trade", f"/v1beta1/options/trades/{OCC}", f"/v1beta1/options/bars/{OCC}",
    "/v1beta1/options", "/v1beta1/options/", "/v1beta1/options/snapshot/SPY", "/v1beta1/options/trades/",
    "/v1beta1/options/tradesX", "/v1beta1/options/snapshotsX", "/v1beta2/options/snapshots/SPY",
    "/v2/options/snapshots/SPY", "/v1beta1/options/snapshots/SPY/trades", "/v1beta1/options/trades/../snapshots",
    "/v1beta1/options/../options/trades", "/v1beta1/options/./trades",
]


@pytest.mark.parametrize("path", OTHER_OPTIONS)
def test_any_other_options_path_waits_for_a_later_yes(path):
    assert not minute._PATH.fullmatch(path)
    refused(path, {"symbols": OCC})


def test_a_refused_request_never_reads_the_keys(monkeypatch):
    def boom():
        raise AssertionError("the keys were read for a refused request")
    monkeypatch.setattr(minute, "_credentials", boom)
    for path in ("/v2/orders", f"/v2/positions/{OCC}/exercise", "/v1beta1/options/quotes"):
        with pytest.raises(minute.MinuteDataError):
            minute._get(path, {"symbols": OCC}, FakeSession())
    with pytest.raises(minute.MinuteDataError):
        minute._get("/v1beta1/options/snapshots", {"symbols": "SPY"}, FakeSession())


# =====================================================================================================================
# the stock paths, as before
# =====================================================================================================================
@pytest.mark.parametrize("path, params", [
    ("/v2/stocks/SPY/bars", {"timeframe": "1Min"}), ("/v2/stocks/BRK.B/quotes", {}),
    ("/v2/stocks/bars", {"symbols": "AAPL,MSFT,BRK.B"}), ("/v1/corporate-actions", {"symbols": "SPY"}),
    ("/v1beta1/news", {"symbols": "AAPL"}),
])
def test_the_stock_paths_still_pass(path, params):
    assert minute._PATH.fullmatch(path)
    admitted(path, params)


@pytest.mark.parametrize("path, params", [
    ("/v2/stocks/bars", {"symbols": OCC}),                     # the stock paths keep their ticker check
    ("/v1/corporate-actions", {"symbols": f"SPY,{OCC}"}), ("/v1beta1/news", {"symbols": OCC}),
    ("/v2/stocks/bars", {"symbols": "AAPL,aapl"}), ("/v2/stocks/bars", {}), ("/v2/stocks/SPY/trades", {}),
    ("/v2/stocks/spy/bars", {}), ("/v2/stocks/../../v1beta1/options/trades", {"symbols": OCC}),
    (f"/v2/stocks/{OCC}/bars", {}),
])
def test_the_stock_paths_still_refuse_what_they_refused(path, params):
    refused(path, params)
