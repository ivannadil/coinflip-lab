"""R001 (research/bank/bank.yaml; card research/drafts/bank/R001-news-filter.md): SEC 8-K filings as dated news, and
D09 with the news filter. Paper research only.

The look-ahead test the card asks for: a filing is never known before its acceptance time. It is checked four ways:
the session rule on hand-made times (15:30 cut, 12:30 on an early close, nights, weekends, holidays); every filing in
the committed table against its session's cut; the lab's scramble test (qlab.stocks.leak) with the filing flags in
the panel, which also catches a planted rule that reads the next session's filings; and moving, removing and adding
filings accepted after a moment, which must leave every decision before that moment unchanged.
"""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from qlab import cal
from qlab.data import sec
from qlab.stocks import leak, news, rules
from tests.test_league4_spec import random_reversal_market, weights

D09 = {"bar_minutes": 30, "component": "trading_hours", "signal": "residual", "formation_sessions": 5,
       "hold_sessions": 10, "picks_per_session": 2, "max_positions": 20, "beta_window": 120, "beta_min_sessions": 80}
NY = "America/New_York"


def ny(text: str) -> pd.Timestamp:
    return pd.Timestamp(text, tz=NY).tz_convert("UTC")


def r001(**over):
    return rules.make("trading_hours_residual_reversal_news", {**D09, **over})


def d09():
    return rules.make("trading_hours_residual_reversal", dict(D09))


# ====================================================================================================== the session rule
def test_a_filing_counts_for_the_first_session_whose_cut_is_at_or_after_it():
    S = cal.sessions("2026-11-20", "2026-12-04")
    cases = {"2026-11-24 15:30:00": "2026-11-24",      # at the cut: that session
             "2026-11-24 15:30:01": "2026-11-25",      # a second later: the next session
             "2026-11-24 16:05": "2026-11-25",         # after the close
             "2026-11-25 07:00": "2026-11-25",         # before the open
             "2026-11-25 12:00": "2026-11-25",         # during the session, before the cut
             "2026-11-25 21:00": "2026-11-27",         # Thanksgiving is closed
             "2026-11-26 10:00": "2026-11-27",         # Thanksgiving itself
             "2026-11-27 12:30": "2026-11-27",         # early close: its cut is 12:30
             "2026-11-27 12:31": "2026-11-30",
             "2026-11-28 09:00": "2026-11-30"}         # Saturday
    got = news.session_of([ny(t) for t in cases], S)
    assert [f"{d:%Y-%m-%d}" for d in got] == list(cases.values())


def test_cuts_are_half_an_hour_before_the_close():
    S = cal.sessions("2026-11-24", "2026-11-30")
    got = [f"{t:%H:%M}" for t in news.cuts(S).tz_convert(NY)]
    assert got == ["15:30", "15:30", "12:30", "15:30"]       # 11-24, 11-25, 11-27 (early close), 11-30


def test_a_filing_after_the_last_cut_has_no_session():
    S = cal.sessions("2026-11-23", "2026-11-24")
    assert news.session_of([ny("2026-11-24 16:00")], S).isna().all()


# ====================================================================================================== the committed table
def test_no_committed_filing_is_known_before_its_acceptance_time():
    """Every 8-K in the table counts for the first session whose cut is at or after its acceptance: that cut is not
    before the acceptance, and the previous session's cut is before it (no later than it needs to be either)."""
    f = news.load_filings()
    f = f[f["form"] == news.FORM]
    S = cal.sessions("2015-09-01", "2027-01-31")
    s = news.session_of(f["accepted_utc"], S)
    assert s.notna().all()
    c = news.cuts(S)
    cut = pd.Series(c, index=S)
    at = cut.reindex(s).to_numpy()
    accepted = f["accepted_utc"].to_numpy()
    assert (at >= accepted).all(), "a filing would be known before its acceptance time"
    pos = S.get_indexer(s)
    assert (pos > 0).all()
    before = c[pos - 1].to_numpy()
    assert (before < accepted).all(), "a filing counts later than the first session that could see it"


def test_the_table_holds_only_8k_reports_with_parsed_times():
    f = news.load_filings()
    assert set(f["form"]) <= {"8-K", "8-K/A"}
    assert f["accepted_utc"].notna().all()
    assert not f.duplicated(["cik", "accession"]).any()
    assert f["accepted_utc"].min() >= pd.Timestamp("2015-09-30", tz="UTC")
    eight = f[f["form"] == "8-K"]
    assert (eight["items"].str.len() > 0).all()


def test_results_reports_cluster_outside_trading_hours():
    """The times are UTC: in New York time, item 2.02 reports cluster before the open and after the close, as
    companies release results (a time-zone slip of four or five hours would move them into the session)."""
    f = news.load_filings()
    f = f[(f["form"] == "8-K") & f["items"].str.contains("2.02", regex=False)]
    t = f["accepted_utc"].dt.tz_convert(NY)
    hour = t.dt.hour + t.dt.minute / 60
    inside = ((hour >= 10) & (hour < 15.5)).mean()
    outside = ((hour >= 6) & (hour < 9.5)).mean() + ((hour >= 16) & (hour < 17.5)).mean()
    assert inside < 0.08 and outside > 0.85


# ====================================================================================================== the flags
def tiny_map_and_filings():
    m = pd.DataFrame([{"key": "A", "cik": 1, "valid_from": "2016-01-01", "valid_to": "2016-03-10"},
                      {"key": "A", "cik": 2, "valid_from": "2016-03-11", "valid_to": "2099-12-31"},
                      {"key": "B", "cik": 3, "valid_from": "2016-01-01", "valid_to": "2099-12-31"}])
    m["valid_from"], m["valid_to"] = pd.to_datetime(m["valid_from"]), pd.to_datetime(m["valid_to"])
    rows = [(1, "a1", "8-K", "2.02,9.01", "2016-03-09 16:30"),      # old CIK, before its switch: counts 03-10
            (1, "a2", "8-K", "5.02", "2016-03-14 08:00"),            # old CIK after the switch: not A's any more
            (2, "a3", "8-K", "4.02", "2016-03-14 09:00"),            # new CIK: counts 03-14
            (2, "a4", "8-K", "2.02", "2016-03-08 07:00"),            # new CIK before its rows begin: not counted
            (3, "b1", "8-K/A", "2.02", "2016-03-15 07:00"),          # an amendment: never counted
            (3, "b2", "8-K", "7.01,9.01", "2016-03-15 07:00"),       # other items: only "any"
            (3, "b3", "8-K", "5.02", "2016-03-16 15:45")]            # after the cut: counts 03-17
    f = pd.DataFrame(rows, columns=["cik", "accession", "form", "items", "t"])
    f["accepted_utc"] = [ny(t) for t in f.pop("t")]
    return m, f


def test_flags_follow_the_map_rows_and_their_dates():
    m, f = tiny_map_and_filings()
    days = cal.sessions("2016-03-07", "2016-03-18")
    out = news.flags(days, ["A", "B", "C"], m, f)
    on = {name: sorted((f"{days[d]:%m-%d}", "ABC"[k]) for d, k in zip(*np.nonzero(arr))) for name, arr in out.items()}
    assert on["sec_202"] == [("03-10", "A")]
    assert on["sec_402"] == [("03-14", "A")]
    assert on["sec_502"] == [("03-17", "B")]
    assert on["sec_any"] == [("03-10", "A"), ("03-14", "A"), ("03-15", "B"), ("03-17", "B")]


def test_filings_outside_the_panel_never_land_on_its_first_or_last_session():
    m, f = tiny_map_and_filings()
    days = cal.sessions("2016-03-11", "2016-03-15")             # starts after a1 (03-10) and a4 (03-08)
    out = news.flags(days, ["A", "B"], m, f)
    assert out["sec_202"].sum() == 0                              # a1 counts for 03-10, before the panel
    assert out["sec_402"][days.get_loc(pd.Timestamp("2016-03-14")), 0] == 1
    days = cal.sessions("2016-03-07", "2016-03-16")             # ends before b3 counts (03-17)
    assert news.flags(days, ["A", "B"], m, f)["sec_502"].sum() == 0


# ====================================================================================================== the rule
def market_with_flags(seed=5, n_days=240, n_keys=24):
    m = random_reversal_market(seed=seed, n_days=n_days, n_keys=n_keys)
    panel = m.panel()
    D, K = panel.U.shape
    for name in news.FLAGS:
        panel.known[name] = np.zeros((D, K))
    return panel


def first_buy(N):
    """(d, k) of the first key bought, and the session it was bought."""
    prev = np.zeros(N.shape[1])
    for d in range(N.shape[0]):
        new = np.flatnonzero((N[d] > 0) & (prev == 0))
        if len(new):
            return d, int(new[0])
        prev = N[d]
    raise AssertionError("the rule never buys on this panel")


def test_with_no_filings_r001_is_d09_exactly():
    panel = market_with_flags()
    W1, N1 = weights(d09(), panel)
    W2, N2 = weights(r001(), panel)
    assert N1.sum() > 0
    assert np.array_equal(N1, N2) and np.array_equal(W1, W2)


@pytest.mark.parametrize("ago,blocked", [(0, True), (2, True), (4, True), (5, False), (-1, False)])
def test_a_filing_in_the_five_sessions_blocks_the_pick(ago, blocked):
    panel = market_with_flags()
    _, N = weights(d09(), panel)
    d, k = first_buy(N)
    panel.known["sec_202"][d - ago, k] = 1.0          # ago -1: the session after the decision
    _, N2 = weights(r001(), panel)
    assert bool(N2[d, k] == 0) is blocked
    if ago == -1:
        assert np.array_equal(N2[:d + 1], N[:d + 1])


def test_a_filing_blocks_the_renewal_too():
    """A held key picked again at its exit close is renewed by D09; with a filing in its window R001 sells it."""
    panel = market_with_flags()
    _, N = weights(d09(), panel)
    hold = D09["hold_sessions"]
    held = N > 0
    for k in range(N.shape[1]):
        d = 0
        while d < N.shape[0]:
            if not held[d, k]:
                d += 1
                continue
            start = d
            while d < N.shape[0] and held[d, k]:
                d += 1
            if d - start > hold:                      # held past its first exit close: renewed there
                exit_day = start + hold
                panel.known["sec_502"][exit_day, k] = 1.0
                _, N2 = weights(r001(), panel)
                assert N2[exit_day, k] == 0
                assert np.array_equal(N2[:exit_day], N[:exit_day])
                return
    pytest.skip("no renewal on this panel")


def test_the_neighbours_read_their_own_items_and_windows():
    panel = market_with_flags()
    _, N = weights(d09(), panel)
    d, k = first_buy(N)
    panel.known["sec_502"][d, k] = 1.0
    panel.known["sec_any"][d, k] = 1.0
    assert weights(r001(news_items=["2.02"]), panel)[1][d, k] > 0          # results only: a 5.02 does not block
    assert weights(r001(news_items=["any"]), panel)[1][d, k] == 0
    panel.known["sec_502"][d, k] = panel.known["sec_any"][d, k] = 0.0
    panel.known["sec_402"][d - 7, k] = 1.0
    assert weights(r001(), panel)[1][d, k] > 0                               # seven sessions ago: outside five
    assert weights(r001(news_sessions=10), panel)[1][d, k] == 0
    panel.known["sec_402"][d - 7, k] = 0.0
    panel.known["sec_402"][d - 3, k] = 1.0
    assert weights(r001(news_sessions=3), panel)[1][d, k] > 0                # three sessions: d-2 to d


def test_bad_parameters_are_refused():
    for bad in ({"news_items": []}, {"news_items": ["8.01"]}, {"news_items": ["any", "2.02"]}, {"news_sessions": 0}):
        with pytest.raises(ValueError):
            r001(**bad)
    with pytest.raises(ValueError):
        r001(news_window=5)


def test_a_panel_without_the_flags_is_refused():
    m = random_reversal_market(seed=31, n_days=128, n_keys=10)
    with pytest.raises(ValueError):
        r001().weights(m.panel().for_rules())


# ====================================================================================================== look-ahead
def leak_panel(seed=31):
    rng = np.random.default_rng(seed)
    panel = random_reversal_market(seed=31, n_days=128, n_keys=10).panel()
    D, K = panel.U.shape
    for name in news.FLAGS:
        panel.known[name] = (rng.random((D, K)) < 0.06).astype(float)
    return panel


def test_r001_passes_the_look_ahead_test():
    panel = leak_panel()
    for over in ({}, {"news_items": ["any"]}, {"news_sessions": 10}):
        out = leak.check(r001(**over), panel, n_points=9, deep_days=2, idle_days=1, max_change_points=36, seed=5)
        assert out["ok"], out["failures"][:4]
        assert out["change_points_total"] > 0


class _ReadsTomorrow(rules.TradingHoursResidualReversalNews):
    """A planted leak: the filter looks at the next session's filings."""
    name = "planted_news_leak"

    def news(self, panel):
        blocked = super().news(panel)
        out = blocked.copy()
        out[:-1] |= blocked[1:]
        return out


def test_the_look_ahead_test_catches_a_rule_that_reads_the_next_sessions_filings():
    panel = leak_panel()
    out = leak.check(_ReadsTomorrow(**D09), panel, n_points=9, deep_days=2, idle_days=1, max_change_points=60, seed=5)
    assert not out["ok"]


def test_filings_after_a_moment_never_change_the_decisions_before_it():
    """Real times: random filings across the panel's sessions. Then every filing accepted after a moment T is moved
    later, dropped or joined by new ones; the flags are rebuilt from the table and R001's decisions at every close
    whose cut is before T stay exactly as they were."""
    rng = np.random.default_rng(11)
    panel = market_with_flags(seed=5, n_days=240, n_keys=24)
    days = panel.days
    keys = list(panel.keys)
    m = pd.DataFrame({"key": keys, "cik": np.arange(1, len(keys) + 1),
                      "valid_from": pd.Timestamp("2015-01-01"), "valid_to": pd.Timestamp("2099-12-31")})
    n = 900
    t0, t1 = days[0].tz_localize(NY).tz_convert("UTC"), (days[-1] + pd.Timedelta(days=1)).tz_localize(NY).tz_convert("UTC")
    secs = rng.uniform(0, (t1 - t0).total_seconds(), n)
    f = pd.DataFrame({"cik": rng.integers(1, len(keys) + 1, n), "accession": [f"x{i}" for i in range(n)], "form": "8-K",
                      "items": rng.choice(["2.02,9.01", "5.02", "4.02", "7.01"], n),
                      "accepted_utc": [t0 + pd.Timedelta(seconds=float(s)) for s in secs]})
    for name, arr in news.flags(days, keys, m, f).items():
        panel.known[name] = arr
    _, N = weights(r001(), panel)
    assert N.sum() > 0
    cuts = news.cuts(days)
    for T_index in (150, 180, 200, 230):
        T = cuts[T_index] + pd.Timedelta(minutes=7)
        later = f["accepted_utc"] > T
        g = f[~later].copy()
        moved = f[later].sample(frac=0.5, random_state=T_index).copy()
        moved["accepted_utc"] = moved["accepted_utc"] + pd.Timedelta(days=3)
        extra = pd.DataFrame({"cik": rng.integers(1, len(keys) + 1, 80), "accession": [f"y{T_index}-{i}" for i in range(80)],
                              "form": "8-K", "items": "2.02", "accepted_utc": [T + pd.Timedelta(minutes=1 + 30 * i) for i in range(80)]})
        g = pd.concat([g, moved, extra], ignore_index=True)
        for name, arr in news.flags(days, keys, m, g).items():
            panel.known[name] = arr
        _, N2 = weights(r001(), panel)
        known_by = int(np.searchsorted(cuts.asi8, T.value, side="right"))     # sessions whose cut is before T
        assert np.array_equal(N2[:known_by], N[:known_by]), f"a decision before {T} changed"
        assert known_by == T_index + 1


# ====================================================================================================== the fetcher
def test_the_fetcher_asks_only_the_sec_paths_it_needs():
    ok = ["https://data.sec.gov/submissions/CIK0000320193.json",
          "https://data.sec.gov/submissions/CIK0000320193-submissions-001.json",
          "https://efts.sec.gov/LATEST/search-index?keysTyped=AAPL"]
    for url in ok:
        assert sec.check_url(url) == url
    bad = ["http://data.sec.gov/submissions/CIK0000320193.json",
           "https://data.sec.gov.evil.example/submissions/CIK0000320193.json",
           "https://user:pw@data.sec.gov/submissions/CIK0000320193.json",
           "https://data.sec.gov:8443/submissions/CIK0000320193.json",
           "https://data.sec.gov/api/xbrl/companyfacts/CIK0000320193.json",
           "https://data.sec.gov/submissions/CIK0000320193.json?x=1",
           "https://www.sec.gov/files/company_tickers.json",
           "https://efts.sec.gov/LATEST/search-index?keysTyped=a&forms=8-K",
           "https://efts.sec.gov/LATEST/search-index?q=AAPL",
           "https://paper-api.alpaca.markets/v2/orders"]
    for url in bad:
        with pytest.raises(sec.SecDataError):
            sec.check_url(url)


def test_the_program_name_names_no_person():
    assert "@" not in sec.USER_AGENT and "mail" not in sec.USER_AGENT.lower()
    assert sec.MAX_PER_SECOND <= 10


class _Resp:
    def __init__(self, status, body=b"{}"):
        self.status_code, self.content = status, body


class _Session:
    def __init__(self, statuses):
        self.statuses, self.calls, self.headers = list(statuses), [], {}

    def get(self, url, timeout=None, allow_redirects=True):
        assert allow_redirects is False
        self.calls.append(url)
        return _Resp(self.statuses.pop(0))


def test_a_refusal_stops_the_run_and_a_redirect_is_not_followed(monkeypatch):
    monkeypatch.setattr(sec, "_throttle", sec._Throttle(1000))
    s = _Session([403])
    monkeypatch.setattr(sec, "_session", s)
    with pytest.raises(sec.SecDataError, match="403"):
        sec.get("https://data.sec.gov/submissions/CIK0000000001.json")
    assert len(s.calls) == 1
    monkeypatch.setattr(sec, "_session", _Session([301]))
    with pytest.raises(sec.SecDataError, match="redirect"):
        sec.get("https://data.sec.gov/submissions/CIK0000000001.json")
    monkeypatch.setattr(sec, "_session", _Session([404]))
    assert sec.get("https://data.sec.gov/submissions/CIK0000000001.json") is None


def test_older_pages_that_end_before_the_start_are_not_fetched(monkeypatch, tmp_path):
    main = {"name": "X", "formerNames": [], "tickers": ["X"],
            "filings": {"recent": {"accessionNumber": ["1"], "form": ["8-K"], "items": ["2.02"],
                                   "acceptanceDateTime": ["2026-01-02T21:00:00.000Z"], "filingDate": ["2026-01-02"],
                                   "reportDate": ["2026-01-02"]},
                        "files": [{"name": "CIK0000000009-submissions-001.json", "filingCount": 1,
                                   "filingFrom": "2016-01-01", "filingTo": "2019-12-31"},
                                  {"name": "CIK0000000009-submissions-002.json", "filingCount": 1,
                                   "filingFrom": "2001-01-01", "filingTo": "2015-06-30"}]}}
    page1 = {"accessionNumber": ["2"], "form": ["8-K"], "items": ["5.02"],
             "acceptanceDateTime": ["2017-05-01T12:00:00.000Z"], "filingDate": ["2017-05-01"], "reportDate": [""]}
    served = {"https://data.sec.gov/submissions/CIK0000000009.json": json.dumps(main).encode(),
              "https://data.sec.gov/submissions/CIK0000000009-submissions-001.json": json.dumps(page1).encode()}
    asked = []

    def fake_get(url):
        asked.append(url)
        return served[url]
    monkeypatch.setattr(sec, "SEC_DIR", tmp_path)
    monkeypatch.setattr(sec, "MANIFEST", tmp_path / "manifest.jsonl")
    monkeypatch.setattr(sec, "get", fake_get)
    meta, f = sec.submissions(9)
    assert sorted(f["accessionNumber"]) == ["1", "2"]
    assert meta["pages"] == 2 and meta["pages_skipped"] == 1
    assert len(asked) == 2
    sec.submissions(9)                                    # from the cache now
    assert len(asked) == 2
    assert len((tmp_path / "manifest.jsonl").read_text().splitlines()) == 2


# ====================================================================================================== the committed map
def test_every_ranked_key_is_mapped_or_says_why():
    ranked = set(sec.ranked_keys()["key"])
    m = news.load_map()
    un = pd.read_csv(news.UNMAPPED)
    assert set(m["key"]) | set(un["key"]) == ranked
    assert not set(m["key"]) & set(un["key"])
    assert set(un["key"]) == set(sec.UNMAPPED)
    assert (un["reason"].str.len() > 20).all()


def test_a_keys_rows_do_not_overlap_and_follow_the_hand_checked_table():
    m = news.load_map()
    assert (m["valid_from"] <= m["valid_to"]).all()
    for key, g in m.groupby("key"):
        g = g.sort_values("valid_from")
        assert (g["valid_from"].iloc[1:].to_numpy() > g["valid_to"].iloc[:-1].to_numpy()).all(), key
        if key in sec.MANUAL:
            assert sorted(g["cik"]) == sorted(c for c, *_ in sec.MANUAL[key]), key
            assert (g["found_by"] == "by hand").all()
        else:
            assert len(g) == 1 and g["found_by"].iloc[0] == "ticker", key


def test_known_traps_are_mapped_to_the_right_company():
    m = news.load_map().set_index("key")
    want = {"SE_20170226": 1373835, "BBT_20191208": 92230, "PARA_20250807": 813828, "SATS_20260623": 1415404,
            "LB_20210802": 701985, "STI_20191208": 750556, "APC_20190808": 773910, "PX_20181030": 884905,
            "ADT_20160501": 1546640, "SNDK_20160511": 1000180, "DD_20170831": 30554, "DOW_20170831": 29915}
    for key, cik in want.items():
        assert int(m.loc[key, "cik"]) == cik, key
    jci = news.load_map().query("key == 'JCI'").sort_values("valid_from")
    assert list(jci["cik"]) == [53669, 833444]


def test_every_mapped_cik_has_filings_in_the_table():
    m = news.load_map()
    f = news.load_filings()
    counts = f[f["form"] == "8-K"].groupby("cik").size()
    missing = sorted(set(m["cik"]) - set(counts.index))
    assert not missing, missing


# ====================================================================================================== the runner
def test_the_runner_records_the_look_first_and_once_and_finishes_an_interrupted_run(monkeypatch, tmp_path):
    """r001.run end to end on a made-up market (prices invented, so nothing here is evidence): it refuses dirty code,
    records lockbox_access before computing, runs the baseline and the four neighbours, records each as a trial once,
    writes its report, and a second call recomputes nothing and records nothing twice."""
    import sqlite3

    from qlab import config
    from qlab.research import cards, evidence, league4, r001
    from qlab.stocks import panel as panel_mod

    rng = np.random.default_rng(3)
    market = random_reversal_market(seed=5, n_days=240, n_keys=24)

    def fake_panel(*args, **kwargs):
        return market.panel()

    def fake_attach(p, *args, **kwargs):
        D, K = p.U.shape
        out = {name: (rng.random((D, K)) < 0.05).astype(float) for name in news.FLAGS}
        p.known.update(out)
        return out
    real_check = leak.check
    monkeypatch.setattr(leak, "check", lambda s, p, **kw: real_check(s, p, n_points=4, deep_days=1, idle_days=1,
                                                                      max_change_points=8, seed=5))
    monkeypatch.setattr(panel_mod, "build_stock_panel", fake_panel)
    monkeypatch.setattr(news, "attach", fake_attach)
    monkeypatch.setattr(cards, "is_committed", lambda path: True)
    monkeypatch.setattr(league4, "_corrections_committed", lambda: None)
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(r001, "REPORTS", tmp_path / "R001")
    monkeypatch.setattr(evidence, "REPORTS", tmp_path / "E001")
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234-dirty")
    with pytest.raises(Exception, match="uncommitted"):
        r001.run(n_twins=12, verbose=False)
    monkeypatch.setattr(cards, "code_sha", lambda: "abc1234")
    calls = []
    real_run_scored = league4.run_scored

    def counted(*args, **kwargs):
        con = sqlite3.connect(tmp_path / "lab.db")
        looked = con.execute("SELECT COUNT(*) FROM lockbox_access WHERE hyp_id='R001'").fetchone()[0]
        con.close()
        calls.append(looked)
        return real_run_scored(*args, **kwargs)
    monkeypatch.setattr(league4, "run_scored", counted)
    report = r001.run(n_twins=12, verbose=False)
    assert calls == [1, 1, 1, 1, 1], "the look must be recorded before the first run is computed"
    assert [r["id"] for r in report["runs"]] == ["R001", "R001.n1", "R001.n2", "R001.n3", "R001.n4"]
    assert [r["params"]["news_items"] for r in report["runs"]][:3] == [["2.02", "4.02", "5.02"], ["2.02"], ["any"]]
    assert [r["params"]["news_sessions"] for r in report["runs"]][3:] == [3, 10]
    assert report["verdict"]["p_bar"] == 0.05 and report["verdict"]["t_hurdle"] == 3.0
    assert (tmp_path / "R001" / "R001.md").exists() and (tmp_path / "R001" / "R001_daily.csv").exists()
    again = r001.run(n_twins=12, verbose=False)
    assert len(calls) == 5, "a finished look is never computed again"
    assert again["verdict"] == report["verdict"]
    con = sqlite3.connect(tmp_path / "lab.db")
    assert con.execute("SELECT COUNT(*) FROM lockbox_access WHERE hyp_id='R001'").fetchone()[0] == 1
    assert con.execute("SELECT COUNT(*) FROM trials WHERE hyp_id='R001' AND kind='bank_rule'").fetchone()[0] == 5
    assert con.execute("SELECT status FROM hypotheses WHERE id='R001'").fetchone()[0] in ("ADOPTABLE", "REJECTED")
    con.close()


def test_the_verdict_needs_all_four_conditions():
    base = {"look_ahead_ok": True, "twin_applicable": True, "twin_p": 0.01, "t_hac": 3.2, "mean_excess_annual": 0.10}
    nbs = [{"look_ahead_ok": True, "mean_excess_annual": m} for m in (0.08, 0.06, 0.07, 0.09)]
    assert r001_verdict([base, *nbs])["passed"]
    assert not r001_verdict([{**base, "twin_p": 0.06}, *nbs])["passed"]
    assert not r001_verdict([{**base, "t_hac": 2.9}, *nbs])["passed"]
    assert not r001_verdict([base, *nbs[:3], {"look_ahead_ok": True, "mean_excess_annual": -0.01}])["passed"]
    assert not r001_verdict([base, *[{**n, "mean_excess_annual": 0.03} for n in nbs]])["passed"]   # median < half
    assert not r001_verdict([base, *nbs[:3], {**nbs[3], "look_ahead_ok": False}])["passed"]


def r001_verdict(rows):
    from qlab.research import r001
    return r001.verdict(rows)
