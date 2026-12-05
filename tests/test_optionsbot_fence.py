"""The data fence after the options addition (research/drafts/options-1/SPEC.md section 13; the owner's yes of
2026-12-04, research/drafts/options-1/APPROVED.md section 2): exactly three options market-data paths on the data
host are admitted, every option symbol must be an OCC symbol, and every trading path and host stays refused. Offline:
the data API is a fake session and the real .env is never read."""
from __future__ import annotations

import pytest

from qlab.data import minute

FAKE_KEY, FAKE_SECRET = "PKTESTKEY000000000001", "fake-secret-value-do-not-leak"
SYM = "SPY261211P00725000"


@pytest.fixture
def keys(monkeypatch):
    monkeypatch.setattr(minute, "_env_file_values", lambda path: {})
    monkeypatch.setenv(minute.KEY_ENV, FAKE_KEY)
    monkeypatch.setenv(minute.SECRET_ENV, FAKE_SECRET)
    monkeypatch.setattr(minute._throttle, "gap", 0.0)


class FakeResponse:
    def __init__(self, status, payload):
        self.status_code, self._payload = status, payload

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses):
        self.responses, self.calls = list(responses), []

    def get(self, url, params=None, headers=None, timeout=None, allow_redirects=True):
        self.calls.append({"url": url, "params": dict(params or {}), "headers": dict(headers or {}),
                           "allow_redirects": allow_redirects})
        return self.responses.pop(0)


TRADING = ("/v2/options/contracts", f"/v2/options/contracts/{SYM}", "/v2/orders", "/v2/orders/abc", "/v2/positions",
           f"/v2/positions/{SYM}", f"/v2/positions/{SYM}/exercise", f"/v2/positions/{SYM}/do-not-exercise",
           "/v2/account", "/v2/account/activities", "/v2/account/activities/OPASN", "/v2/assets/SPY", "/v2/clock",
           "https://paper-api.alpaca.markets/v2/orders", "https://api.alpaca.markets/v2/account",
           "paper-api.alpaca.markets/v2/orders", "//paper-api.alpaca.markets/v2/orders")
OTHER_OPTIONS = ("/v1beta1/options/bars", "/v1beta1/options/quotes/latest", "/v1beta1/options/trades/latest",
                 "/v1beta1/options/meta/exchanges", "/v1beta1/options/meta/conditions/trade",
                 "/v1beta1/options/quotes", "/v1beta1/options/snapshots/SPY/x", "/v1beta1/options/snapshots/spy",
                 "/v1beta1/options/snapshots/", "/v1beta1/options/snapshots/../../v2/orders",
                 "/v1beta1/options/snapshots/SPY..", "/v1beta1/options/snapshots/S/../../v2/orders",
                 "/v1beta1/options/trades/../../v2/orders", "/v1beta1/options/snapshotsX", "/v1beta1/options",
                 "/v1beta2/options/snapshots", "/v1beta1/options/snapshots/SPY?x=../v2/orders")


def test_exactly_three_options_paths_are_admitted_on_the_data_host():
    for path in ("/v1beta1/options/snapshots/SPY", "/v1beta1/options/snapshots", "/v1beta1/options/trades"):
        assert minute._PATH.fullmatch(path), path
    for path in ("/v2/stocks/SPY/bars", "/v2/stocks/SPY/quotes", "/v2/stocks/bars", "/v1/corporate-actions",
                 "/v1beta1/news"):                                          # the older paths are still there
        assert minute._PATH.fullmatch(path), path
    assert minute.DATA_HOST == "https://data.alpaca.markets"


@pytest.mark.parametrize("path", TRADING + OTHER_OPTIONS)
def test_every_trading_path_and_host_and_every_other_options_path_stays_refused(keys, path):
    session = FakeSession([FakeResponse(200, {"ok": True})])
    with pytest.raises(minute.MinuteDataError, match="refusing"):
        minute._get(path, {"symbols": SYM}, session)
    assert session.calls == []                                              # nothing was sent anywhere


def test_option_symbols_must_be_occ_symbols(keys):
    for path in ("/v1beta1/options/snapshots", "/v1beta1/options/trades"):
        for bad in ({}, {"symbols": ""}, {"symbols": "SPY"}, {"symbols": f"{SYM},SPY"}, {"symbols": f"{SYM},,{SYM}"},
                    {"symbols": "spy261211p00725000"}, {"symbols": "SPY261211P0072500"},
                    {"symbols": "SPY1261211P00725000"}, {"symbols": "TOOLONG261211P00725000"},
                    {"symbols": f"{SYM},../v2/orders"}, {"symbols": "SPY261211X00725000"}):
            session = FakeSession([FakeResponse(200, {})])
            with pytest.raises(minute.MinuteDataError):
                minute._get(path, bad, session)
            assert session.calls == []
    assert minute._option_symbol(SYM) == SYM and minute._option_symbol("A270115C00000500") == "A270115C00000500"
    with pytest.raises(minute.MinuteDataError, match="not an OCC option symbol"):
        minute._option_symbol("AAPL")
    # the stock paths keep their ticker check: an option symbol is not a ticker there
    for path in ("/v2/stocks/bars", "/v1/corporate-actions"):
        with pytest.raises(minute.MinuteDataError):
            minute._get(path, {"symbols": SYM}, FakeSession([FakeResponse(200, {})]))


def test_the_admitted_options_paths_go_to_the_data_host_only_with_no_redirect_and_no_key_in_errors(keys):
    session = FakeSession([FakeResponse(200, {"snapshots": {}}), FakeResponse(200, {"snapshots": {}}),
                           FakeResponse(200, {"trades": {}})])
    minute._get("/v1beta1/options/snapshots/SPY", {"feed": "indicative", "type": "put"}, session)
    minute._get("/v1beta1/options/snapshots", {"symbols": f"{SYM},SPY261218P00728000", "feed": "indicative"}, session)
    minute._get("/v1beta1/options/trades", {"symbols": SYM, "start": "2026-12-11T20:40:00Z"}, session)
    assert [c["url"] for c in session.calls] == ["https://data.alpaca.markets/v1beta1/options/snapshots/SPY",
                                                 "https://data.alpaca.markets/v1beta1/options/snapshots",
                                                 "https://data.alpaca.markets/v1beta1/options/trades"]
    assert all(c["allow_redirects"] is False for c in session.calls)
    redirect = FakeSession([FakeResponse(302, {"message": "moved"})])
    with pytest.raises(minute.MinuteDataError, match="redirect") as err:
        minute._get("/v1beta1/options/snapshots/SPY", {}, redirect)
    assert FAKE_KEY not in str(err.value) and FAKE_SECRET not in str(err.value) and len(redirect.calls) == 1
    refused = FakeSession([FakeResponse(403, {"message": "subscription does not permit"})])
    with pytest.raises(minute.MinuteDataError) as err:
        minute._get("/v1beta1/options/trades", {"symbols": SYM}, refused)
    assert "403" in str(err.value) and FAKE_KEY not in str(err.value) and FAKE_SECRET not in str(err.value)
