"""R001 news filter: clean-room answers for the audit pairs.

Built only from the card (research/drafts/bank/R001-news-filter.md), data/reference/sec/{cik_map.csv,
filings_8k.csv.gz, README.md} and the XNYS calendar of exchange_calendars. No prices, no qlab, no tests.

Primary reading (see R001-filter-cleanroom.md for every choice):
  * listed 8-K: form == "8-K" exactly (8-K/A never), items split on "," and matched as whole tokens;
  * session a filing counts for: the first XNYS session whose cut (15:30 New York, 12:30 on a 13:00 early close)
    is at or after the acceptance time (UTC converted to America/New_York);
  * which company a key is: the cik_map row whose valid_from..valid_to (both included) covers the session the filing
    counts for (so on a window that straddles a registrant switch, each session uses its own CIK);
  * blocked at d: some listed 8-K of the key counts for one of the N sessions ending at d (N = 5, 3 or 10).
Sensitivity readings are computed beside it and every pair whose answer depends on a reading is listed.
"""
import json
import sys
from pathlib import Path

import exchange_calendars as xc
import numpy as np
import pandas as pd

ROOT = Path("/Users/ishanv/coinflip-lab-loop")
SEC = ROOT / "data/reference/sec"
OUT = ROOT / "research/audits"

VARIANTS = {  # name: (item set or None for any items, number of sessions)
    "baseline": ({"2.02", "4.02", "5.02"}, 5),
    "n1": ({"2.02"}, 5),
    "n2": (None, 5),
    "n3": ({"2.02", "4.02", "5.02"}, 3),
    "n4": ({"2.02", "4.02", "5.02"}, 10),
}

# ---------------------------------------------------------------- calendar and cuts
cal = xc.get_calendar("XNYS")
sessions = cal.sessions_in_range("2015-01-02", "2027-06-30")
closes_ny = cal.closes.loc[sessions].dt.tz_convert("America/New_York")
close_hm = closes_ny.dt.strftime("%H:%M")
assert set(close_hm) == {"16:00", "13:00"}, set(close_hm)
sess_dates = pd.DatetimeIndex(sessions.date).as_unit("ns")  # naive dates; every datetime is forced to ns
early = (close_hm == "13:00").to_numpy()


def cuts_at(full_hm, early_hm):
    loc = [pd.Timestamp(f"{d.date()} {early_hm if e else full_hm}", tz="America/New_York")
           for d, e in zip(sess_dates, early)]
    return pd.DatetimeIndex(loc).tz_convert("UTC").as_unit("ns")


CUT = cuts_at("15:30", "12:30")
assert (CUT.asi8 == pd.DatetimeIndex(cal.closes.loc[sessions] - pd.Timedelta(minutes=30)).as_unit("ns").asi8).all()
CUT_CLOSE = cuts_at("16:00", "13:00")      # sensitivity: cut at the close
CUT_DECISION = cuts_at("15:45", "12:45")   # sensitivity: cut at the decision
pos_of = {d: i for i, d in enumerate(sess_dates)}
assert sess_dates.asi8[0] == pd.Timestamp("2015-01-02").value

# ---------------------------------------------------------------- inputs
cmap = pd.read_csv(SEC / "cik_map.csv", dtype=str, keep_default_na=False)
cmap["vf"] = pd.to_datetime(cmap["valid_from"]).dt.as_unit("ns")
cmap["vt"] = pd.to_datetime(cmap["valid_to"]).dt.as_unit("ns")
fil = pd.read_csv(SEC / "filings_8k.csv.gz", dtype=str, keep_default_na=False)
fil["acc"] = pd.to_datetime(fil["accepted_utc"], utc=True).dt.as_unit("ns")
fil["acc_ny"] = fil["acc"].dt.tz_convert("America/New_York")
fil["itemset"] = fil["items"].str.split(",").apply(frozenset)
pairs = pd.read_csv(OUT / "R001-filter-pairs.csv", dtype=str)


def counted_session_index(times_utc, cuts):
    """index of the first session whose cut >= the time (side='left' keeps equality in today's session)."""
    idx = np.searchsorted(cuts.as_unit("ns").asi8, pd.DatetimeIndex(times_utc).as_unit("ns").asi8, side="left")
    assert (idx < len(cuts)).all()
    return idx


fil["s_idx"] = counted_session_index(fil["acc"], CUT)
fil["s_date"] = sess_dates[fil["s_idx"].to_numpy()]
fil["s_idx_close"] = counted_session_index(fil["acc"], CUT_CLOSE)
fil["s_idx_dec"] = counted_session_index(fil["acc"], CUT_DECISION)
# time-zone sensitivities: a fixed EST offset (no daylight saving) and UTC read as New York time
_naive_cut = pd.DatetimeIndex([pd.Timestamp(f"{d.date()} {'12:30' if e else '15:30'}") for d, e in zip(sess_dates, early)]).as_unit("ns")
_acc_naive_est = pd.DatetimeIndex((fil["acc"].dt.tz_localize(None) - pd.Timedelta(hours=5))).as_unit("ns")
_acc_naive_utc = pd.DatetimeIndex(fil["acc"].dt.tz_localize(None)).as_unit("ns")
fil["s_idx_est"] = np.searchsorted(_naive_cut.asi8, _acc_naive_est.asi8, side="left")
fil["s_idx_utc_as_ny"] = np.searchsorted(_naive_cut.asi8, _acc_naive_utc.asi8, side="left")
fil["s_idx_no_early"] = counted_session_index(fil["acc"], cuts_at("15:30", "15:30"))
fil["s_idx_strict"] = np.searchsorted(CUT.asi8, pd.DatetimeIndex(fil["acc"]).as_unit("ns").asi8, side="right")  # cut must be strictly after
# filing-date clock (sensitivity): the first session on or after the EDGAR filing date
fil["s_idx_fdate"] = np.searchsorted(sess_dates.asi8, pd.DatetimeIndex(pd.to_datetime(fil["filing_date"])).as_unit("ns").asi8, side="left")


def listed(df, items, form_ok=("8-K",)):
    m = df["form"].isin(form_ok)
    if items is not None:
        m &= df["itemset"].apply(lambda s: not s.isdisjoint(items))
    return df[m]


def rows_of(key):
    return cmap[cmap["key"] == key]


def window(d, n):
    i = pos_of[pd.Timestamp(d)]
    return i - n + 1, i


def blocking(key, d, items, n, reading="session_row", sidx="s_idx", forms=("8-K",)):
    """listed filings that block key at d under a reading of 'which company a key is'."""
    lo, hi = window(d, n)
    lf = listed(fil, items, forms)
    lf = lf[(lf[sidx] >= lo) & (lf[sidx] <= hi)]
    rows = rows_of(key)
    if reading == "session_row":      # the row covering the session the filing counts for
        sdate = sess_dates[lf[sidx].to_numpy()]
        keep = np.zeros(len(lf), bool)
        for r in rows.itertuples():
            keep |= ((lf["cik"] == r.cik).to_numpy() & (sdate >= r.vf) & (sdate <= r.vt))
        return lf[keep]
    if reading == "decision_row":     # the row covering d, used for the whole window
        r = rows[(rows.vf <= pd.Timestamp(d)) & (rows.vt >= pd.Timestamp(d))]
        return lf[lf["cik"].isin(r["cik"])]
    if reading == "acceptance_row":   # the row covering the New York calendar date of acceptance
        adate = pd.DatetimeIndex(lf["acc_ny"].dt.tz_localize(None).dt.normalize()).as_unit("ns")
        keep = np.zeros(len(lf), bool)
        for r in rows.itertuples():
            keep |= ((lf["cik"] == r.cik).to_numpy() & (adate >= r.vf) & (adate <= r.vt))
        return lf[keep]
    if reading == "any_row":          # every CIK the key ever had, dates ignored
        return lf[lf["cik"].isin(rows["cik"])]
    raise ValueError(reading)


def describe(df):
    out = []
    for r in df.sort_values("acc").itertuples():
        out.append({"cik": r.cik, "accession": r.accession, "form": r.form, "items": r.items,
                    "accepted_utc": r.accepted_utc, "accepted_ny": r.acc_ny.strftime("%Y-%m-%d %a %H:%M:%S %Z"),
                    "filing_date": r.filing_date, "counts_for": str(sess_dates[r.s_idx].date())})
    return out


# ---------------------------------------------------------------- primary answers
answers, detail = {}, {}
for p in pairs.itertuples():
    k = f"{p.key}|{p.session}"
    answers[k], detail[k] = {}, {}
    for v, (items, n) in VARIANTS.items():
        b = blocking(p.key, p.session, items, n)
        answers[k][v] = bool(len(b))
        lo, hi = window(p.session, n)
        detail[k][v] = {"window": [str(sess_dates[lo].date()), str(sess_dates[hi].date())], "filings": describe(b)}

# ---------------------------------------------------------------- sensitivities
SENS = {
    "decision_row": dict(reading="decision_row"),
    "acceptance_row": dict(reading="acceptance_row"),
    "any_row": dict(reading="any_row"),
    "cut_at_close": dict(sidx="s_idx_close"),
    "cut_at_decision": dict(sidx="s_idx_dec"),
    "filing_date_clock": dict(sidx="s_idx_fdate"),
    "count_8KA": dict(forms=("8-K", "8-K/A")),
    "fixed_EST_offset": dict(sidx="s_idx_est"),
    "utc_read_as_NY": dict(sidx="s_idx_utc_as_ny"),
    "early_close_ignored": dict(sidx="s_idx_no_early"),
    "tie_at_cut_goes_next": dict(sidx="s_idx_strict"),
}
diffs = {}
for name, kw in SENS.items():
    for p in pairs.itertuples():
        k = f"{p.key}|{p.session}"
        for v, (items, n) in VARIANTS.items():
            alt = bool(len(blocking(p.key, p.session, items, n, **kw)))
            if alt != answers[k][v]:
                diffs.setdefault(name, []).append((k, v, answers[k][v], alt))

# ---------------------------------------------------------------- coverage of the map over each window
coverage = []
for p in pairs.itertuples():
    lo, hi = window(p.session, 10)
    rows = rows_of(p.key)
    for i in range(lo, hi + 1):
        s = sess_dates[i]
        c = rows[(rows.vf <= s) & (rows.vt >= s)]["cik"].tolist()
        if len(c) != 1:
            coverage.append((f"{p.key}|{p.session}", str(s.date()), c, hi - i))

# ---------------------------------------------------------------- registrant switches: filings the session map drops
switch_drops = []
for key, rows in cmap.groupby("key"):
    if len(rows) < 2:
        continue
    rows = rows.sort_values("vf")
    for r in rows.itertuples():
        own = fil[(fil["cik"] == r.cik) & (fil["form"] == "8-K")]
        sdate = sess_dates[own["s_idx"].to_numpy()]
        out = own[((sdate < r.vf) | (sdate > r.vt)) & (sdate >= rows.vf.min()) & (sdate <= rows.vt.max())]
        out = out[(sess_dates[out["s_idx"].to_numpy()] >= r.vf - pd.Timedelta(days=10)) & (sess_dates[out["s_idx"].to_numpy()] <= r.vt + pd.Timedelta(days=10))]
        dup = set(fil.loc[fil["cik"].isin(set(rows.cik) - {r.cik}), "accession"])
        for f in out.itertuples():
            switch_drops.append({"key": key, "cik": r.cik, "row": f"{r.valid_from}..{r.valid_to}", "accession": f.accession,
                                 "items": f.items, "accepted_ny": f.acc_ny.strftime("%Y-%m-%d %a %H:%M:%S %Z"),
                                 "counts_for": str(sess_dates[f.s_idx].date()), "also_filed_under_other_cik": f.accession in dup})

with open(OUT / "R001-filter-cleanroom.json", "w") as fh:
    json.dump(answers, fh, indent=1, sort_keys=True)
with open(OUT / "R001_filter_cleanroom_detail.json", "w") as fh:
    json.dump({"detail": detail, "sensitivity_diffs": diffs,
               "window_sessions_without_exactly_one_cik": coverage, "switch_drops": switch_drops}, fh, indent=1, sort_keys=True, default=str)

counts = {v: sum(a[v] for a in answers.values()) for v in VARIANTS}
print("blocked counts:", counts, "of", len(answers))
for name in SENS:
    print(f"{name}: {len(diffs.get(name, []))} differing answers")
    for d in diffs.get(name, []):
        print("   ", d)
print("window sessions (up to d-9) without exactly one CIK:")
for c in coverage:
    print("   ", c)
print("8-K filings of a two-row key's CIK that count for a session (within 10 days of the switch) outside that row:")
for d in switch_drops:
    print("   ", d)
