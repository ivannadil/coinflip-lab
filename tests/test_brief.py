"""The daily message (`qlab brief`, qlab/reports/brief.py; row 2 of the full review of 2026-12-24, the owner's yes of
2026-12-25): every bot in one small table beside the account it must beat and the market, what each did, and what went
wrong.

What is pinned here: the table's figures are the bots' own records and nothing else; a warning is told once, and again
only while it is still true; the owner's own exit rule is named when it acts; what cannot be read or checked is said and
hides nothing else; a late message is about now; one evening and one morning message for a session, never two at once.

Synthetic prices in a throwaway home, no network, and nothing is sent.
"""
import json
import threading
import time
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import yaml

from qlab import cal, config
from qlab.notify.discord import Notifier
from qlab.reports import brief
from qlab.stocks import costs  # noqa: F401  (it fixes the path of a file when it is first imported: not in a made-up home)

from .live_fixtures import lab, ny, write_cache  # noqa: F401  (pytest fixture)

MON, TUE, WED, THU = "2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24"       # Thursday closes at 13:00
NEXT = "2026-12-28"
H4 = "h004_month_end_rebalancing_flow_v1"
H7 = "h007_month_end_treasuries_tlt_v1"
BOTS = [
    {"id": H4, "strategy": "rebalance_flow", "params": {"stock": "SPY", "bond": "IEF", "window": 5, "threshold": 0.0,
     "lag": 0}, "stage": "shadow", "capital_fraction": 0.2, "card": "H004.md", "promoted": "2026-12-12T01:00:00+00:00"},
    {"id": H7, "strategy": "month_end_window", "params": {"symbol": "TLT", "window": 3}, "stage": "shadow",
     "capital_fraction": 0.2, "card": "H007.md", "promoted": "2026-12-12T01:00:00+00:00"},
]
COINS = [{**b, "id": f"{b['id']}_coin", "stage": "control", "control": {"mode": "auto", "seed": 11}} for b in BOTS]
STACK = {"due": None, "start": "2026-12-15", "config": {"state": "on"},
         "booked": {"rebalance": False, "restated": 0, "warnings": [], "error": None, "next": NEXT}}


MACHINE, RANGES, TICK = brief._machine, brief._ranges, brief._tick


class Sends:
    """A notifier that keeps what it is given and answers as Discord would."""

    def __init__(self, **answer):
        self.sent, self.answer = [], {"delivered": True, "kept": False, "attempts": 1, "status": 204, **answer}

    def send(self, level, title, text):
        self.sent.append((level, title, text))
        return dict(self.answer)


class Made:
    """A made-up lab with six bots and four sessions booked."""

    def __init__(self, lab, monkeypatch):  # noqa: F811
        self.lab, self.paths, self.mp = lab, lab.paths, monkeypatch
        self.stack = json.loads(json.dumps(STACK))
        write_cache(end="2026-12-31", dividends={("SPY", TUE): 2.0})
        for name, body in (("bots", {"bots": BOTS + COINS}), ("stockbot", {"rules": [{"id": "D09"}]}),
                           ("optionsbot", {"cards": [{"id": "O01"}, {"id": "O02"}]})):
            self.settings(name, body)
        monkeypatch.setattr(brief, "_machine", lambda look: [])
        monkeypatch.setattr(brief, "_ranges", lambda names: [])
        monkeypatch.setattr(brief, "_tick", lambda last, at: [])
        monkeypatch.setattr(brief, "_tickers", lambda: {"AAA_2001-01-02": "AAA", "BBB_2001-01-02": "BBB"})
        monkeypatch.setattr(brief, "_stack_status", lambda look: {
            **self.stack, "due": self.stack["due"] or f"{brief.latest_close(look.at):%Y-%m-%d}"})
        self.funds()
        self.stock()
        self.options()
        self.stackbook()

    def settings(self, name, body):
        path = self.paths.config_dir / f"{name}.yaml"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(body))

    # -- the fund bots
    def state(self, at=f"{THU} 18:00"):
        from qlab.live.state import StateStore
        return StateStore(self.paths.paper_db, clock=lambda: f"{pd.Timestamp(at, tz='UTC').isoformat()}")

    def decide(self, session, segment, **weights):
        st = self.state()
        phase = "PRE_OPEN" if segment == "day" else "PRE_CLOSE"
        for bot, symbols in ((H4, ("SPY", "IEF")), (H7, ("TLT",))):
            for s in symbols:
                st.record_decision(session, phase, bot, "shadow", s, segment, session, weights.get(s, 0.0), 0.0, 0.0,
                                   100.0, False, "log", None)
        st.close()

    def phases(self, session, **status):
        st = self.state()
        for p in ("PRE_OPEN", "POST_OPEN", "PRE_CLOSE", "POST_CLOSE"):
            if status.get(p, "DONE"):
                st.set_phase(session, p, status.get(p, "DONE"))
        st.close()

    def alert(self, at, session, severity, title, body="", key=None):
        st = self.state(at)
        assert st.record_alert(session, severity, title, body, key)
        st.close()

    def funds(self):
        self.lab.broker()                                                          # makes the paper book's own tables
        for s in (MON, TUE, WED, THU):
            self.phases(s)
        self.decide(WED, "night")
        self.decide(THU, "day")
        self.decide(THU, "night", IEF=1.0)

    # -- the stock bot
    def stockbook(self):
        from qlab.stockbot.ledger import Ledger
        return Ledger(self.paths.var / "stockbot" / "state.db")

    def stock(self):
        led = self.stockbook()
        with led.tx() as con:
            for book, values in (("rule", (10000.0, 10100.0, 10050.0, 10160.0)),
                                 ("control", (10000.0, 10010.0, 10020.0, 10030.0))):
                for i, (s, v) in enumerate(zip((MON, TUE, WED, THU), values)):
                    led.put_mark(con, s, "D09", book, v, v / values[i - 1] - 1.0 if i else 0.0, 0.0, 0.0, 18)
            led.put_fills(con, THU, "CLOSE_BOOK", "D09", "rule", [("AAA_2001-01-02", "buy", 0.05, 10.0, 9.0, 10.0, 0.1),
                                                                  ("BBB_2001-01-02", "sell", 0.05, 10.0, 9.0, 10.0, 0.1)])
            led.put_fills(con, THU, "CLOSE_BOOK", "D09", "control", [("CCC_2001-01-02", "buy", 0.05, 1.0, 9.0, 9.0, 0.1)])
        for s in (MON, TUE, WED, THU):
            for p in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
                led.set_phase(s, p, "DONE")
        led.close()

    # -- the options bot
    def optionsbook(self):
        from qlab.optionsbot.ledger import Ledger
        return Ledger(self.paths.var / "optionsbot" / "state.db")

    def options(self):
        led = self.optionsbook()
        with led.tx() as con:
            for book, held, values in (("O01", "SPY261231P00740000", (100000.0, 100100.0, 100200.0, 100400.0)),
                                       ("O01.control", None, (100000.0, 100300.0, 100400.0, 100500.0)),
                                       ("O02", None, (100030.0, 99900.0, 99800.0, 99700.0)),
                                       ("O02.control", None, (100030.0, 100100.0, 100200.0, 100300.0))):
                start = 100000.0
                for i, (s, v) in enumerate(zip((MON, TUE, WED, THU), values)):
                    led.put_mark(con, s, book, v, v / (values[i - 1] if i else start) - 1.0, 0.0, v, 0.0, None, False,
                                 700.0, held)
            led.add_events(con, TUE, 3, "DECIDE", "O01", [("sale", 395.0, {"symbol": "SPY261224P00726000"})])
            led.add_events(con, THU, 3, "DECIDE", "O01", [
                ("buy", -5.0, {"symbol": "SPY261224P00726000", "step": "close_out"}),
                ("sale", 390.0, {"symbol": "SPY261231P00740000"})])
        for s in (MON, TUE, WED, THU):
            for p in ("OPEN_BOOK", "DECIDE", "CLOSE_BOOK"):
                led.set_phase(s, p, "DONE")
        led.close()

    # -- the stack bot
    def stackbook(self):
        from qlab.stackbot.ledger import Ledger
        led = Ledger(self.paths.var / "stackbot" / "state.db")
        with led.tx() as con:
            for book, values in (("stack", (10000.0, 10020.0, 9990.0)), ("control", (10000.0, 10000.0, 9996.0))):
                for i, s in enumerate((WED, THU)):
                    con.execute("INSERT INTO marks (session, book, e_prev, e_close, n_long, n_short) VALUES (?, ?, ?, ?, "
                                "99, 94)", (s, book, values[i], values[i + 1]))
        led.close()

    def stackbook_open(self):
        from qlab.stackbot.ledger import Ledger
        return Ledger(self.paths.var / "stackbot" / "state.db")

    # -- the lab itself
    def healthy(self):
        """The looks at the lab itself, all in order."""
        from qlab.live import cli_live
        from qlab.research import promote
        self.mp.setattr(brief, "_machine", MACHINE)
        self.mp.setattr(cli_live, "_scheduler_line", lambda: "launchd job installed and loaded")
        self.mp.setattr(cli_live, "_data_line", lambda settings, expected: f"  data through: {expected} (current)")
        self.mp.setattr(promote, "frozen_report", lambda path=None: {H4: "unchanged since promotion"})
        self.mp.setattr(brief.shutil, "disk_usage", lambda p: SimpleNamespace(free=9.0e9))
        self.log("backup.log", f"{WED}T21:30:03-08:00 OK /x/{WED} (lab.db ok)")
        self.compared({"at": "2026-12-24T05:31:00+00:00", "gaps": [], "new": []})

    def log(self, name, *lines):
        self.paths.logs.mkdir(parents=True, exist_ok=True)
        (self.paths.logs / name).write_text("".join(f"{x}\n" for x in lines))

    def compared(self, *nights):
        path = self.paths.reports / "ops" / "price-check.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(n) + "\n" for n in nights))

    def killed(self):
        self.paths.kill_file.parent.mkdir(parents=True, exist_ok=True)
        self.paths.kill_file.write_text("x")

    def said(self, *headings, text="text"):
        """Messages already recorded: ("2026-12-24T13:46+00:00", "morning"), ..."""
        path = brief.notes_file(self.paths)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# notes\n" + "".join(f"\n## {t} {kind} [INFO] (PAPER)\n\n{text}\n" for t, kind in headings))

    def evening(self, session=THU, now=f"{THU} 16:26"):
        return brief.evening(self.paths, session, ny(now))

    def morning(self, session=THU, now=f"{THU} 08:46"):
        return brief.morning(self.paths, session, ny(now))


@pytest.fixture
def made(lab, monkeypatch):  # noqa: F811
    return Made(lab, monkeypatch)


def rows(text):
    """{name: [cells]} of the table in a message."""
    inside = text.split("```")[1].strip("\n").splitlines()
    return {x.split()[0]: x.split()[1:] for x in inside[2:]}


# --------------------------------------------------------------------------------------------- how figures are written
def test_a_figure_has_one_decimal_a_sign_and_never_a_minus_zero():
    assert [brief.pct(x) for x in (0.0128, -0.0128, 0.0004, -0.0004, 0.0, None, float("nan"))] == [
        "+1.3", "-1.3", "0.0", "0.0", "0.0", "?", "?"]
    assert brief.dollars(390) == "$390" and brief.dollars(-840.4, signed=True) == "-$840"
    assert brief.dollars(1240, signed=True) == "+$1,240"
    assert brief.day_words("2026-12-03") == "3 Dec" and brief.day_words(THU, True) == "Thu 24 Dec"
    assert brief._dates("no new entries on 2026-12-23") == "no new entries on 23 Dec"


def test_the_table_fits_a_phone():
    r = [brief.Row("Stack", -0.1234, -0.2345, 0.3456, 1.2345), brief.Row("D09")]
    text = brief.table(r, -0.0291)
    assert max(len(x) for x in text.splitlines()) <= 30
    assert text.splitlines()[2].split() == ["Stack", "-12.3", "-23.4", "+34.6", "+123"]
    assert text.splitlines()[3].split() == ["D09", "?", "?", "?", "?"]
    assert text.splitlines()[-1].split() == ["SPY", "-2.9"]


def test_a_long_name_moves_the_columns_and_does_not_break_them():
    text = brief.table([brief.Row("D09-news-filter", 0.01, 0.02, 0.03, 0.04), brief.Row("H004", 0.01, 0.02, 0.03, 0.04)], 0.0)
    lines = text.splitlines()
    assert lines[2].split() == ["D09-news", "+1.0", "+2.0", "+3.0", "+4.0"] and len({len(x) for x in lines[1:4]}) == 1
    assert [lines[1].index("Today") + 5, lines[1].index("beat") + 4] == [lines[2].index("+1.0") + 4, lines[2].index("+3.0") + 4]


@pytest.mark.parametrize("n, total, words", [(6, 6, "all six bots ran"), (5, 6, "five of six bots ran"), (0, 0, "no bot is on"),
                                             (0, 6, "none of the six bots ran"), (12, 12, "all 12 bots ran")])
def test_the_count_of_the_title(n, total, words):
    assert brief._count(n, total) == words


# --------------------------------------------------------------------------------------------- the market beside each bot
def test_the_market_is_spy_with_its_dividends_over_the_same_days(made):
    m = brief.Market()
    p = lambda day, col: made.lab.raw("SPY", day, col)              # noqa: E731
    assert m.day(TUE) == pytest.approx((p(TUE, "close") + 2.0) / p(MON, "close") - 1)
    assert m.day(THU) == pytest.approx(p(THU, "close") / p(WED, "close") - 1)
    by_hand = (p(TUE, "close") + 2.0) / p(MON, "close") * p(WED, "close") / p(TUE, "close")
    assert m.since(MON, "close", WED) == pytest.approx(by_hand - 1)
    assert m.since(MON, "open", WED) == pytest.approx(by_hand * p(MON, "close") / p(MON, "open") - 1)
    assert m.since(MON, "open", MON) == pytest.approx(p(MON, "close") / p(MON, "open") - 1)
    assert m.since("2026-12-25", "close", NEXT) is None                              # not a session: no figure
    gone = brief.Market(brief.Market().px.drop(pd.Timestamp(WED)))
    assert gone.day(THU) is None and gone.day(WED) is None


def test_the_fund_bots_total_is_the_monitors_result_with_the_interest_on_top(made):
    from qlab.data import store
    from qlab.research import monitor
    for promoted, whole in (("2026-11-30T15:00:00+00:00", True), ("2026-11-28T01:30:00+00:00", False)):
        for b in (*BOTS, *COINS):
            total, first_night = monitor.total_returns(b, promoted, "2026-12-31")
            check = monitor.check_bot(b, promoted=promoted, n_boot=10)
            assert first_night is whole and check["first_night_counted"] is whole and len(total) == check["sessions"]
            rate = store.load("^IRX")["close"].iloc[0] / 100.0
            days = pd.Series(total.index, index=total.index).diff().dt.days.fillna(1.0).to_numpy()
            idle = rate / 365.0 * days.sum()                      # at most this much interest, at least none
            excess = check["realised"]
            assert excess - 1e-9 <= float((1 + total).prod() - 1) <= excess + 2.0 * idle + 1e-6
    cut, _ = monitor.total_returns(BOTS[0], "2026-11-28T01:30:00+00:00", THU)
    assert cut.index[-1] == pd.Timestamp(THU)
    none, _ = monitor.total_returns({**BOTS[0], "promoted": None})
    assert not len(none)


# --------------------------------------------------------------------------------------------- the evening message
def test_the_evening_message_shows_every_bot_by_its_own_records(made):
    from qlab.research import monitor
    m = made.evening()
    market = brief.Market()
    t = rows(m.text)
    assert list(t) == ["H004", "H007", "D09", "O01", "O02", "Stack", "SPY"]
    assert t["D09"] == ["+1.1", "+1.6", "+0.3", brief.pct(market.since(MON, "close", THU))]
    assert t["O01"] == ["+0.2", "+0.4", "+0.5", brief.pct(market.since(MON, "close", THU))]
    assert t["O02"] == ["-0.1", "-0.3", "+0.3", brief.pct(market.since(MON, "close", THU))]
    assert t["Stack"] == ["-0.3", "-0.1", "0.0", brief.pct(market.since(WED, "open", THU))]
    r, whole = monitor.total_returns(BOTS[0], until=THU)
    assert not whole and t["H004"][:2] == [brief.pct(r.iloc[-1]), brief.pct((1 + r).prod() - 1)]
    assert t["H004"][3] == brief.pct(market.since(r.index[0], "open", THU))
    assert t["SPY"] == [brief.pct(market.day(THU))]
    assert m.level == "INFO"
    assert m.title == f"Thu 24 Dec (short day): all six bots ran, SPY {brief.pct(market.day(THU))}%"
    for line in ("H004: in IEF (Treasuries).", "H007: in cash.", "D09: bought AAA; sold BBB; holds 18 stocks.",
                 "O01: its put ended +$390; sold a 740 put to 31 Dec for $390.", "O02: no trade; in cash.",
                 "None is proven yet.", "Nothing needs you."):
        assert line in m.text, line
    assert "D09 is" in m.text or "D09 and" in m.text                              # it leads its control here
    assert "Went wrong" not in m.text and "CCC" not in m.text                     # the control's trades are not D09's


def test_a_fund_bots_copy_is_measured_to_the_same_day_as_the_bot(made, monkeypatch):
    asked, real = [], brief._fund_returns

    def returns(entry, promoted, until):
        asked.append((entry["id"], f"{pd.Timestamp(until):%Y-%m-%d}"))
        r, whole = real(entry, promoted, until)
        return (r[:-1] if entry["id"] == H4 else r), whole                       # H004's last day cannot be computed
    monkeypatch.setattr(brief, "_fund_returns", returns)
    t = rows(made.evening().text)
    assert t["H004"][0] == "?" and dict(asked)[f"{H4}_coin"] == WED and dict(asked)[f"{H7}_coin"] == THU


def test_one_stock_is_no_plural(made):
    led = made.stockbook()
    led.con.execute("UPDATE marks SET held=1")
    led.con.commit()
    led.close()
    assert "holds 1 stock." in made.evening().text and "D09   1 stock\n" in made.morning(NEXT, f"{NEXT} 08:35").text


def test_it_reads_in_half_a_minute_even_on_a_bad_day(made):
    made.phases(THU, PRE_OPEN="FAILED", PRE_CLOSE="FAILED")
    for i in range(12):
        made.alert(f"{THU} 15:{i:02}", THU, "WARNING", f"Something number {i} went wrong", key=f"x{i}")
    m = made.evening()
    outside = m.text.split("```")[0] + m.text.split("```")[2]
    assert len(outside.split()) <= 150 and len(m.text) < 1800
    assert m.text.count("\n- ") == brief.MAX_ITEMS + 1 and "- and 6 more (`qlab status`)" in m.text


def test_the_standing_line_names_who_leads_the_account_it_must_beat():
    row = lambda n, a, b: brief.Row(n, 0.0, a, b, 0.0)              # noqa: E731
    say = brief._standing
    assert say([row("A", 0.1, 0.2), row("B", 0.1, 0.1)]).startswith("None is ahead of the account it must beat.")
    assert say([row("A", 0.3, 0.2), row("B", 0.1, 0.1)]).startswith("Only A is ahead of the account it must beat.")
    assert say([row("A", 0.3, 0.2), row("B", 0.3, 0.1), row("C", 0, 1)]).startswith("A and B are ahead of the accounts")
    assert say([row("A", 0.3, 0.2), row("B", 0.3, 0.1)]).startswith("All are ahead of the accounts they must beat.")
    assert say([brief.Row("A")]) == "Too early for a comparison."
    same = row("O01", 0.0004, 0.0001)                          # the table shows 0.0 beside 0.0: nobody is ahead
    assert say([same]).startswith("None is ahead")


def test_the_worst_comes_first_and_is_never_the_one_cut_off(made):
    for i in range(8):
        made.alert(f"{THU} 15:{i:02}", THU, "WARNING", f"Something number {i} went wrong", key=f"x{i}")
    made.alert(f"{THU} 16:00", THU, "ERROR", "POST_OPEN raised ValueError", key="error:POST_OPEN")
    m = made.evening()
    assert m.level == "ERROR" and "Went wrong:\n- POST_OPEN raised ValueError.\n- Something number 0" in m.text


# --------------------------------------------------------------------------------------------- the owner's own exit rule
@pytest.mark.parametrize("step, paid, line", [
    ("stop", 1660.0, "Your exit rule stopped its loss early on the copy of O01: bought back for $1,660, sold for $820 "
                     "(-$840)."),
    ("take_profit", 155.0, "Your exit rule took its profit early on the copy of O01: bought back for $155, sold for $820 "
                           "(+$665).")])
def test_the_message_says_when_the_owners_exit_rule_buys_a_put_back_early(made, step, paid, line):
    led = made.optionsbook()
    with led.tx() as con:
        led.add_events(con, TUE, 3, "DECIDE", "O01.n4", [("sale", 820.0, {"symbol": "SPY261231P00705000"})])
        led.add_events(con, THU, 3, "DECIDE", "O01.n4", [("buy", -paid, {"symbol": "SPY261231P00705000", "step": step})])
    led.close()
    assert line in made.evening().text
    assert "exit rule" not in made.evening(WED, f"{WED} 16:26").text                # another day's is not repeated
    late = line.replace(" early on", " early on 24 Dec on")                         # no evening message was sent that day
    assert late in made.morning(NEXT, f"{NEXT} 08:46").text
    made.said((f"{THU}T21:26+00:00", "evening"))
    assert "exit rule" not in made.morning(NEXT, f"{NEXT} 08:46").text


def test_a_put_bought_back_on_its_last_day_is_not_the_exit_rule(made):
    led = made.optionsbook()
    with led.tx() as con:
        led.add_events(con, THU, 3, "DECIDE", "O01.n4", [("buy", -5.0, {"symbol": "SPY261224P00726000",
                                                                        "step": "close_out"})])
    led.close()
    assert "exit rule" not in made.evening().text


def test_an_assigned_put_says_what_it_bought(made):
    led = made.optionsbook()
    with led.tx() as con:
        led.add_events(con, THU, 4, "CLOSE_BOOK", "O02", [("assigned", -74000.0, {"symbol": "SPY261224P00740000",
                                                                                   "strike": 740.0, "n": 1})])
    led.close()
    assert "O02: its put was assigned: it bought 100 SPY at 740 and sells them at the next open." in made.evening().text


# --------------------------------------------------------------------------------------------- told once
def test_a_warning_is_told_once_in_the_first_message_after_it(made):
    said = "D09's decision of 23 Dec did not match a replay, so that day does not count as clean."
    led = made.stockbook()
    led.alert_once(WED, "check:mismatch", "WARNING", f"Stock bot [PAPER]: self-check: the decision of {WED} differed", "x")
    led.con.execute("UPDATE alerts SET at='2026-12-23T21:51:22+00:00'")             # 16:51, after that evening's message
    led.con.commit()
    led.close()
    made.said(("2026-12-23T21:26+00:00", "evening"))
    morning = made.morning()
    assert said in morning.text and morning.level == "WARNING"
    made.said(("2026-12-23T21:26+00:00", "evening"), ("2026-12-24T13:46+00:00", "morning"))
    evening = made.evening()
    assert said not in evening.text and evening.level == "INFO" and "Nothing needs you." in evening.text


def test_a_warning_of_the_very_moment_of_the_last_message_was_in_it(made):
    """A message tells what was recorded up to the moment it read the records, and its heading has that moment to the
    second: nothing is told twice, and nothing that came while it was made is lost."""
    made.alert(f"{THU} 21:26:10", THU, "WARNING", "In time", key="a")
    made.alert(f"{THU} 21:26:11", THU, "WARNING", "A second later", key="b")
    now = ny(f"{THU} 16:26:10")
    m = brief.evening(made.paths, THU, now)
    assert "In time." in m.text and "A second later" not in m.text and m.at == now
    brief.record("evening", m, made.paths, Sends())
    assert f"## {THU}T21:26:10+00:00 evening [WARNING] (PAPER)" in brief.notes_file(made.paths).read_text()
    m = made.morning(NEXT, f"{NEXT} 08:35")
    assert "In time" not in m.text and "A second later." in m.text


def test_the_view_of_a_past_day_ends_three_hours_after_its_close(made):
    made.alert(f"{WED} 22:30", WED, "WARNING", "That evening", key="a")                       # 17:30 in New York
    made.alert(f"{THU} 14:00", THU, "WARNING", "The next morning", key="b")
    led = made.stockbook()
    led.alert_once(WED, "x", "WARNING", "Stock bot [PAPER]: found the next morning", "x")
    led.con.execute("UPDATE alerts SET at=?", (f"{THU}T14:00:00+00:00",))
    led.con.commit()
    led.close()
    text = made.evening(WED, f"{THU} 16:26").text
    assert "That evening." in text and "next morning" not in text
    assert "The next morning." in made.evening().text and "D09: found the next morning." in made.evening().text


def test_a_message_shown_again_has_the_warnings_it_was_sent_with(made):
    made.alert(f"{THU} 15:00", THU, "ERROR", "POST_OPEN raised ValueError", key="error:POST_OPEN")
    m = made.evening()
    assert "POST_OPEN raised ValueError." in m.text
    brief.record("evening", m, made.paths, Sends())
    assert made.evening(now=f"{THU} 17:10").text == m.text


def test_what_closed_by_itself_is_not_told_at_all(made):
    """The price download came late, the lab waited and then went on: the owner has nothing to know."""
    made.alert(f"{THU} 13:40", THU, "WARNING", "PRE_OPEN waiting: last bar is not 2026-12-23 (data is stale)",
               key="retry:PRE_OPEN:last bar is not 2026-12-23 (data is stale)")
    m = made.evening()
    assert "waiting" not in m.text and "late" not in m.text and m.level == "INFO"


def test_a_missed_window_is_one_sentence_with_its_reason(made):
    for phase, why in (("PRE_OPEN", "last bar is not 2026-12-23 (data is stale)"),
                       ("PRE_CLOSE", "missing or old near-close quotes: IEF, SPY")):
        hour = "14" if phase == "PRE_OPEN" else "17"
        made.alert(f"{THU} {hour}:00", THU, "WARNING", f"{phase} waiting: {why}", key=f"retry:{phase}:{why}"[:80])
        made.alert(f"{THU} {hour}:50", THU, "WARNING", f"{phase} failed for {THU}", key=f"skip:{phase}")
    made.phases(THU, PRE_OPEN="FAILED", PRE_CLOSE="FAILED")
    made.said(("2026-12-24T13:46+00:00", "morning"))
    m = made.evening()
    assert ("Went wrong: H004 and H007: no decision at the open (the prices came late) or at the close (the live quotes "
            "came late).") in m.text
    assert m.level == "ERROR" and "four of six bots ran" in m.title
    made.said(("2026-12-24T13:46+00:00", "morning"), ("2026-12-24T21:26+00:00", "evening"))
    assert "no decision" not in made.morning(NEXT, f"{NEXT} 08:46").text


def test_a_window_nobody_ran_in_is_a_warning(made):
    made.alert(f"{THU} 14:30", THU, "WARNING", f"PRE_OPEN skipped for {THU}", key="skip:PRE_OPEN")
    made.phases(THU, PRE_OPEN="SKIPPED")
    m = made.evening()
    assert "H004 and H007: no decision at the open (no run started in time)." in m.text and m.level == "WARNING"


def test_a_state_that_lasts_is_told_every_time(made):
    led = made.optionsbook()
    led.set_flag("suspended:O02", {"session": MON, "why": "fall"})
    led.close()
    for m in (made.evening(), made.evening(WED, f"{WED} 16:26"), made.morning()):
        assert "O02: suspended, only buys back." in m.text and "Needs you:" in m.text and "Nothing needs you" not in m.text
    assert made.evening().level == "ERROR"


def test_the_first_message_after_a_silence_goes_back_to_the_last_one(made):
    made.said(("2026-12-22T21:26+00:00", "evening"))                         # nothing was sent on the 23rd
    made.alert(f"{WED} 15:00", WED, "ERROR", "POST_OPEN raised ValueError", key="error:POST_OPEN")
    assert "POST_OPEN raised ValueError." in made.morning().text
    made.said(("2026-11-02T21:26+00:00", "evening"))                         # weeks ago: only the last session's news
    made.alert("2026-12-01 15:00", "2026-12-01", "ERROR", "An old fault", key="error:X")
    assert "An old fault" not in made.morning().text


def test_a_decision_the_final_prices_would_not_give_is_told_once_and_names_its_bot(made):
    """The table of such breaks has no time of its own, and one is found on the evening after: the warning has both."""
    made.alert(f"{THU} 21:12", WED, "WARNING", "Decision parity break", f"{H4} IEF night", key="parity")
    said = "H004: decided otherwise on 23 Dec than the final prices give."
    m = made.evening()
    assert f"Went wrong: {said}" in m.text and m.level == "WARNING"
    made.said((f"{THU}T21:26+00:00", "evening"))
    assert "decided otherwise" not in made.morning(NEXT, f"{NEXT} 08:35").text


def test_a_bot_that_stood_aside_is_named_with_the_reason_and_did_not_run(made):
    made.alert(f"{THU} 14:40", THU, "WARNING", "Stale data: no new entries", f"{H7}: last bar is not {WED}; {H7}_coin: "
               f"last bar is not {WED}", key="stale:PRE_OPEN")
    m = made.evening()
    assert "H007: stood aside at the open on 24 Dec (the prices came late)." in m.text and "five of six bots ran" in m.title
    made.said((f"{THU}T14:45+00:00", "morning"))                                          # told before the open
    m = made.evening()
    assert "stood aside" not in m.text and "five of six bots ran (not H007), SPY" in m.title


@pytest.mark.parametrize("at, session, key", [(f"{WED} 14:40", WED, "stale:PRE_OPEN"), (f"{THU} 14:40", THU, "parity")])
def test_yesterdays_or_another_warning_is_no_missed_day(made, at, session, key):
    made.alert(at, session, "WARNING", "A warning", f"{H7}: what it says", key=key)
    assert "all six bots ran" in made.evening().title


@pytest.mark.parametrize("bot, state, name, mine", [
    (H4, "halved", "H004", False), (H4, "suspended", "H004", True), (f"{H7}_coin", "suspended", "H007's coin-flip copy", True)])
def test_a_fund_bot_its_loss_rule_holds_back_is_told_every_time(made, bot, state, name, mine):
    st = made.state()
    st.set_bot_risk(bot, state, 0.5, state == "suspended", 0.12, "x")
    st.close()
    for m in (made.evening(), made.morning(NEXT, f"{NEXT} 08:35")):
        assert f"{'Needs you' if mine else 'Went wrong'}: {name} is {state}: 12% below its peak." in m.text


def test_the_accounts_review_needs_the_owner(made):
    st = made.state()
    st.set_flag("portfolio_review", THU)
    st.close()
    for m in (made.evening(), made.morning(NEXT, f"{NEXT} 08:35")):
        assert m.level == "ERROR" and "Needs you: The account's fall from its peak waits for your review." in m.text
    made.alert(f"{THU} 20:00", THU, "CRITICAL", "Portfolio drawdown 11%: new entries stopped", key="dd-now")
    text = made.evening().text
    assert "Needs you:\n- Portfolio drawdown 11%: new entries stopped.\n- The account's fall" in text


@pytest.mark.parametrize("flag, said", [("suspended", "D09: suspended, sells only."),
                                        ("stop_active:D09:review", "D09: a stop rule asks for your review."),
                                        ("stop_active:D09:flag", "D09: a stop rule asks for your review.")])
def test_a_stock_bot_that_is_stopped_or_under_review_needs_the_owner(made, flag, said):
    led = made.stockbook()
    led.set_flag(flag, THU)
    led.close()
    for m in (made.evening(), made.morning(NEXT, f"{NEXT} 08:35")):
        assert f"Needs you: {said}" in m.text


def test_the_copies_orders_that_did_not_trade_are_counted(made):
    st = made.state()
    with st.conn:
        for i, state in enumerate(("rejected", "expired", "filled")):
            st.conn.execute("INSERT INTO orders (client_order_id, bot_id, session, state) VALUES (?, ?, ?, ?)",
                            (f"x{i}", f"{H4}_coin", THU, state))
    st.close()
    assert "2 of the coin-flip copies' paper orders did not trade." in made.evening().text


def test_a_bot_outside_its_own_history_is_told_on_the_right_side(made, monkeypatch):
    from qlab.research import monitor
    monkeypatch.setattr(brief, "_ranges", RANGES)
    flags = {H4: ["above the 95th percentile of its own history for a window this long: suspect a bug or luck first"],
             H7: ["below the 5th percentile of its own history for a window this long"], f"{H7}_coin": ["below the 5th percentile"]}
    monkeypatch.setattr(monitor, "check_all", lambda: [{"id": i, "flags": f} for i, f in flags.items()])
    text = made.evening().text
    assert "H004 is above the range its own history gives: a bug or luck until shown otherwise." in text
    assert "H007 is below the range" in text and text.count("the range its own history") == 2


# --------------------------------------------------------------------------------------------- what cannot be read
def test_a_price_file_or_notes_nobody_can_read_do_not_stop_the_message(made):
    """Three small faults used to end in an error before anything was sent, and nobody heard of it."""
    (config.CACHE / "daily" / "SPY.csv.gz").write_bytes(b"no archive")
    brief.notes_file(made.paths).parent.mkdir(parents=True, exist_ok=True)
    brief.notes_file(made.paths).write_bytes(b"\xff\xfe\n## yesterday morning [INFO] (PAPER)\n\n## 2026-12-24T13:46+00:00 "
                                             b"morning [INFO] (PAPER)\n\nx\n")
    assert [k for _, k in brief.recorded(made.paths)] == ["morning"]
    m = made.evening()
    t = rows(m.text)
    assert m.title == ("Thu 24 Dec (short day): four of six bots ran (not H004 or H007), SPY's close is missing") and \
        m.level == "ERROR"
    assert t["SPY"] == ["?"] and t["D09"] == ["+1.1", "+1.6", "+0.3", "?"]
    assert "SPY's stored prices could not be read (" in m.text
    assert "SPY   ?" in made.morning(NEXT, f"{NEXT} 08:35").text


def test_a_close_of_spy_that_is_missing_is_no_figure(made):
    from qlab.data import store
    m = brief.evening(made.paths, THU, ny(f"{THU} 16:26"), store.load("SPY").drop(pd.Timestamp(THU)))
    assert m.title.endswith("SPY's close is missing") and rows(m.text)["SPY"] == ["?"]


def test_a_ledger_that_cannot_be_read_keeps_its_rows_and_the_rest_goes_out(made):
    (made.paths.var / "optionsbot" / "state.db").write_text("not a database")
    m = made.evening()
    t = rows(m.text)
    assert t["O01"] == t["O02"] == ["?", "?", "?", "?"] and t["D09"][0] == "+1.1"
    assert "four of six bots ran" in m.title and m.level == "ERROR"
    assert "The records of the options bot could not be read (DatabaseError)." in m.text


def test_a_settings_file_that_cannot_be_read_is_said(made):
    (made.paths.config_dir / "stockbot.yaml").write_text("rules: [")
    m = made.evening()
    assert rows(m.text)["Stock"] == ["?", "?", "?", "?"] and "The records of the stock bot could not be read" in m.text
    assert m.level == "ERROR" and "five of six bots ran" in m.title


def test_a_bot_the_owner_stopped_is_said_and_is_no_fault(made):
    (made.paths.config_dir / "stockbot.yaml").unlink()
    (made.paths.config_dir / "optionsbot.yaml").rename(made.paths.config_dir / "optionsbot.yaml.off")
    made.stack["config"]["state"] = "off"
    m = made.evening()
    assert list(rows(m.text)) == ["H004", "H007", "SPY"] and "all two bots ran" in m.title and m.level == "INFO"
    for line in ("The stock bot is stopped", "The options bot is stopped", "Stack 2 is stopped"):
        assert line in m.text


def test_a_fund_bot_that_is_suspended_in_the_settings_did_not_run(made):
    made.settings("bots", {"bots": [{**BOTS[0], "stage": "suspended"}, BOTS[1], *COINS]})
    m = made.evening()
    assert "H004: suspended in config/bots.yaml, so it holds nothing." in m.text and "five of six bots ran" in m.title


def unbooked(made):
    """D09's close of Thursday is not in its ledger."""
    led = made.stockbook()
    led.con.execute("DELETE FROM phases WHERE session=? AND phase='CLOSE_BOOK'", (THU,))
    led.con.execute("DELETE FROM marks WHERE session=?", (THU,))
    led.con.commit()
    led.close()


def test_a_close_that_is_not_booked_yet_is_waited_for_and_then_a_warning(made):
    unbooked(made)
    m = made.evening(now=f"{THU} 13:25")
    assert "\nStill working on the close: D09.\n" in m.text and m.running == ["D09"] and "Went wrong" not in m.text
    assert rows(m.text)["D09"][0] == "?" and m.level == "INFO" and "five of six bots ran" in m.title
    m = made.evening(now=f"{THU} 13:35")
    assert "D09: today's close is not booked." in m.text and m.level == "WARNING" and not m.running
    assert "D09: the close of 24 Dec is not booked." in made.evening(now="2026-12-26 11:00").text      # a late message
    m = made.morning(NEXT, f"{NEXT} 08:46")
    assert "D09: the close of 24 Dec is not booked." in m.text and "NOT ready" in m.title and m.level == "ERROR"


def test_the_fund_bots_close_is_waited_for_in_the_same_way(made):
    made.phases(THU, POST_CLOSE="FAILED")                                                     # it is tried again
    m = made.evening(now=f"{THU} 13:25")
    assert "\nStill working on the close: H004 and H007.\n" in m.text and "Went wrong" not in m.text
    m = made.evening(now=f"{THU} 13:35")
    assert "Went wrong: H004 and H007: today's close is not booked." in m.text and "four of six bots ran" in m.title


def test_a_missing_decision_is_said_even_when_the_bot_raised_no_warning(made):
    for book, who in ((made.stockbook(), "D09"), (made.optionsbook(), "O01 and O02")):
        book.con.execute("DELETE FROM phases WHERE session=? AND phase='DECIDE'", (THU,))
        book.con.commit()
        book.close()
        assert f"{who}: no decision on 24 Dec, so everything was kept." in made.evening().text
    m = made.evening()
    assert "three of six bots ran, SPY" in m.title and m.level == "WARNING"                 # the text names all three


# --------------------------------------------------------------------------------------------- the stack bot
def test_the_stack_bots_day_is_told_from_its_own_status(made):
    made.stack["booked"].update(rebalance=True, warnings=["USO has no price for 2026-12-22 (the next decision is refused "
                                                          "until it is back)"])
    m = made.evening()
    assert "Stack 2: changes its holdings at Monday's open." in m.text
    assert "Stack 2: USO has no price for 22 Dec (the next decision is refused until it is back)." in m.text
    assert m.level == "WARNING"
    made.said(("2026-12-24T21:26+00:00", "evening"), text=m.text)
    m = made.morning(NEXT, f"{NEXT} 08:46")
    assert "Stack 2 changes its holdings at the open" in m.text and "USO" not in m.text       # told on Thursday evening
    made.stack["booked"]["error"] = "no decision on 2026-12-24: the fund prices of 2026-12-22 are missing"
    m = made.evening()
    assert "Stack 2: no decision on 24 Dec: the fund prices of 22 Dec are missing." in m.text and m.level == "ERROR"
    assert "five of six bots ran" in m.title
    made.said((f"{THU}T21:26+00:00", "evening"), text=m.text)
    m = made.morning(NEXT, f"{NEXT} 08:35")
    assert "no decision" not in m.text and "NOT ready" not in m.title                          # the evening had it
    made.said()
    made.stack.update(due=THU, booked=None, due_error=f"the download of {THU} failed")
    assert made.evening(now=f"{THU} 13:25").running == ["Stack"]                                # it tries again
    m = made.evening()
    assert "Went wrong: Stack 2: the download of 24 Dec failed." in m.text and m.level == "ERROR"


def test_the_loss_review_of_the_stack_bot_is_told_every_time(made):
    made.stack["booked"]["warnings"] = ["a review is due: 10% below its peak"]
    m = made.evening()
    made.said((f"{THU}T21:26+00:00", "evening"), text=m.text)
    for m in (m, made.morning(NEXT, f"{NEXT} 08:35")):
        assert "Needs you: Stack 2: a review is due: 10% below its peak." in m.text


def test_what_the_stack_bot_decides_after_the_evening_message_is_told_in_the_morning(made):
    """It has until 45 minutes after the close to decide when a fund's price is late, and the evening message goes out
    before that. A decision that failed then was told to nobody: the bot sends nothing itself."""
    made.stack.update(due=THU, booked=None, due_error=f"no decision yet: USO has no price for {THU}")
    code, _ = brief.send("evening", made.paths, ny(f"{THU} 13:36"), notifier=Sends())
    assert code == 0 and "Stack 2: no decision yet: USO has no price for 24 Dec." in brief.notes_file(made.paths).read_text()
    failed = f"no decision on {THU}: the fund prices were not complete by 13:55, so every sleeve keeps its holdings"
    made.stack.update(booked={"line": "", "next": NEXT, "rebalance": False, "error": failed, "warnings": ["a check differs"]})
    m = made.morning(NEXT, f"{NEXT} 08:46")
    assert "Stack 2: no decision on 24 Dec: the fund prices were not complete by 13:55, so every sleeve" in m.text
    assert m.level == "ERROR" and "Stack 2: a check differs." in m.text
    made.phases(NEXT, POST_OPEN=None, PRE_CLOSE=None, POST_CLOSE=None)
    made.stack["booked"].update(error=None, warnings=[], rebalance=True)                    # decided late, but well
    m = made.morning(NEXT, f"{NEXT} 08:46")
    assert "no decision" not in m.text and "Stack 2 changes its holdings at the open" in m.text and m.level == "INFO"


def test_a_close_the_stack_bot_has_not_booked_stays_told_until_it_is(made):
    """An evening message sent late, on the next morning, has the same sentence; the lab is not ready all the same."""
    made.stack.update(due=THU, booked=None)
    made.phases(NEXT, POST_OPEN=None, PRE_CLOSE=None, POST_CLOSE=None)
    late = made.evening(now=f"{NEXT} 08:41").text
    assert "Stack 2: the close of 24 Dec is not booked." in late
    made.said((f"{NEXT}T13:41+00:00", "evening"), text=late)
    m = made.morning(NEXT, f"{NEXT} 08:46")
    assert "Went wrong: Stack 2: the close of 24 Dec is not booked." in m.text and m.title.endswith("NOT ready for the open")


def test_only_the_evening_message_of_that_session_makes_it_no_news(made):
    made.stack["booked"]["warnings"] = ["a check differs"]
    text = made.evening().text
    for at, kind, again in ((f"{WED}T21:26+00:00", "evening", True), (f"{THU}T13:46+00:00", "morning", True),
                            (f"{THU}T21:26+00:00", "evening", False), ("2026-12-26T19:00+00:00", "evening", False),
                            (f"{NEXT}T13:41+00:00", "morning", True),                       # this morning's, made again
                            (f"{NEXT}T14:00+00:00", "evening", True)):                      # after this one
        made.said((at, kind), text=text)
        assert ("Stack 2: a check differs." in made.morning(NEXT, f"{NEXT} 08:46").text) is again, (at, kind)
    made.said((f"{THU}T21:26+00:00", "evening"))
    with brief.notes_file(made.paths).open("a") as fh:                        # a note of another kind says it
        fh.write(f"\n## {THU}T21:40+00:00 check-in [ERROR] (PAPER)\n\n{text}\n")
    assert "Stack 2: a check differs." in made.morning(NEXT, f"{NEXT} 08:46").text
    made.said((f"{THU}T21:26+00:00", "evening"), text=text)
    assert "Stack 2: a check differs." in made.evening(now=f"{THU} 17:00").text              # made again, it has all of it


def test_the_stack_bots_first_day_is_no_fault(made):
    made.stack.update(start=THU, due=THU, booked=None, first_run_line={"next": NEXT, "error": None})
    m = made.evening()
    assert "Stack 2: made its first decision; it buys at Monday's open." in m.text and m.level == "INFO"
    assert "all six bots ran" in m.title
    m = made.morning(NEXT, f"{NEXT} 08:35")
    assert "Today: Stack 2 makes its first purchases at the open." in m.text and m.title.endswith(": ready for the open")
    made.stack.update(start=NEXT)                                                    # before it: no row, no word
    assert "Stack" not in made.evening().text


def test_a_run_of_the_stack_bot_that_failed_after_its_day_was_booked_is_told_once(made):
    """That bot sends no message of its own."""
    led = made.stackbook_open()
    with led.tx() as con:
        led.incident(con, THU, "runner:error", {"error": f"ValueError: no row for {WED}"}, f"{THU}T21:20:00+00:00")
        led.incident(con, THU, "runner:killed", {}, f"{THU}T21:22:00+00:00")
        led.incident(con, THU, "price_gone", {"text": "x"}, f"{THU}T21:20:00+00:00")                # on its line already
    led.close()
    text = made.evening().text
    assert "Stack 2: a run failed on 24 Dec (ValueError: no row for 23 Dec)." in text
    assert "Stack 2: a run hung and was ended on 24 Dec." in text and "price_gone" not in text
    made.said((f"{THU}T21:26+00:00", "evening"))
    assert "a run" not in made.morning(NEXT, f"{NEXT} 08:35").text


def test_a_stack_bot_whose_records_or_settings_are_lost_keeps_its_row(made):
    made.stack["config"]["state"] = "error"
    m = made.evening()
    assert "Needs you: Stack 2: its settings file (config/stackbot.yaml) cannot be read." in m.text
    made.stack["config"]["state"] = "on"
    (made.paths.var / "stackbot" / "state.db").unlink()
    m = made.evening()
    assert "Needs you: Stack 2: its records (var/stackbot/state.db) are gone." in m.text and m.level == "ERROR"
    assert rows(m.text)["Stack"] == ["?"] * 4 and "five of six bots ran (not Stack 2), SPY" in m.title


def test_the_stack_bots_own_status_has_the_words_the_message_reads(tmp_path):
    """The real bot on made-up data: its status and ledger carry every field the message uses."""
    from qlab.stackbot import bot as B

    from .test_stackbot_build import at, days
    from .test_stackbot_gaps import holed_bot
    b = holed_bot(tmp_path / "stackbot")
    for d in days("2026-12-15", "2026-12-18"):
        b.run(at(d))
    b.close()
    st = B.status(at("2026-12-18", "16:30"), root=tmp_path / "stackbot", cfg_state="on")
    assert st["due"] == "2026-12-18" and st["config"]["state"] == "on"
    assert {"rebalance", "restated", "warnings", "error", "next"} <= set(st["booked"])
    assert st["booked"]["rebalance"] and str(st["booked"]["next"])[:10] == "2026-12-21"


# --------------------------------------------------------------------------------------------- the morning message
def test_the_morning_message_says_what_each_bot_holds_and_what_is_due(made):
    made.said(("2026-12-24T21:26+00:00", "evening"))
    m = made.morning(NEXT, f"{NEXT} 08:35")
    assert m.title == "Mon 28 Dec: ready for the open" and m.level == "INFO"
    lines = m.text.split("```")[1].strip("\n").splitlines()
    assert lines[:6] == ["H004  IEF (Treasuries)", "H007  cash", "D09   18 stocks", "O01   740 put to 31 Dec", "O02   cash",
                         "Stack 99 long, 94 short"]
    assert lines[6] == f"SPY   {made.lab.raw('SPY', THU, 'close'):,.2f} on 24 Dec"
    assert "Today:" not in m.text and m.text.endswith("Nothing needs you.")
    assert "Today: O01's put ends today." in made.morning("2026-12-31", "2026-12-31 08:46").text


def test_the_morning_shows_the_decision_for_todays_open_once_it_is_made(made):
    made.phases(NEXT, POST_OPEN=None, PRE_CLOSE=None, POST_CLOSE=None)
    made.decide(NEXT, "day", TLT=1.0)
    lines = made.morning(NEXT, f"{NEXT} 08:46").text.split("```")[1].strip("\n").splitlines()
    assert lines[:2] == ["H004  cash", "H007  TLT (long Treasuries)"]


def test_the_morning_is_not_ready_while_the_prices_are_late(made):
    why = "last bar is not 2026-12-24 (data is stale)"
    made.phases(NEXT, PRE_OPEN="RETRY", POST_OPEN=None, PRE_CLOSE=None, POST_CLOSE=None)
    made.alert(f"{NEXT} 13:32", NEXT, "WARNING", f"PRE_OPEN waiting: {why}", key=f"retry:PRE_OPEN:{why}")
    m = made.morning(NEXT, f"{NEXT} 08:46")
    assert m.title == "Mon 28 Dec: NOT ready for the open" and m.level == "ERROR"
    assert "H004 and H007: no decision for the open yet (the prices came late)." in m.text


def test_the_morning_says_when_the_decision_has_not_run(made):
    assert "has not run" not in made.morning(NEXT, f"{NEXT} 08:39").text
    for first in ("08:40", "08:46"):                                     # from the first minute the message is made
        m = made.morning(NEXT, f"{NEXT} {first}")
        assert "H004 and H007: the decision for the open has not run yet." in m.text and m.level == "WARNING"


@pytest.mark.parametrize("state, said", [
    ("kill switch", "The kill switch is on"), ("tick", "The lab's scheduler has not run for 180 minutes."),
    ("missed window", "H004 and H007: no decision at the open (the prices came late)."),
    ("no run", "H004 and H007: the decision for the open has not run yet.")])
def test_the_title_of_the_morning_never_says_ready_when_the_bots_can_not_trade(made, monkeypatch, state, said):
    now = f"{NEXT} 08:35"
    made.said((f"{THU}T21:26+00:00", "evening"))
    if state == "kill switch":
        monkeypatch.setattr(brief, "_machine", brief._kill_switch)
        made.killed()
    elif state == "tick":
        monkeypatch.setattr(brief, "_tick", TICK)
        st = made.state()
        st.set_flag("last_tick", f"{NEXT}T10:35:00+00:00")
        st.close()
    elif state == "missed window":
        now = f"{NEXT} 09:20"
        made.phases(NEXT, PRE_OPEN="FAILED", POST_OPEN=None, PRE_CLOSE=None, POST_CLOSE=None)
        made.alert(f"{NEXT} 13:40", NEXT, "WARNING", "PRE_OPEN waiting", key="retry:PRE_OPEN:last bar is old")
        made.alert(f"{NEXT} 14:18", NEXT, "WARNING", f"PRE_OPEN skipped for {NEXT}", key="skip:PRE_OPEN")
    else:
        now = f"{NEXT} 08:46"
    m = made.morning(NEXT, now)
    assert m.title == "Mon 28 Dec: NOT ready for the open" and said in m.text and m.level == "WARNING"


# --------------------------------------------------------------------------------------------- the machine
def test_a_late_evening_message_is_about_now(made):
    """The Mac slept from Thursday's close to Saturday or to Monday morning. The message used to look at Thursday
    evening: it said "Nothing needs you" with the kill switch on, and what had happened since was in no message at all."""
    made.healthy()
    made.said((f"{THU}T13:46+00:00", "morning"))
    made.alert("2026-12-26 03:00", THU, "ERROR", "POST_CLOSE raised ValueError", key="error:POST_CLOSE")
    made.alert(f"{NEXT} 13:32", NEXT, "CRITICAL", "Portfolio drawdown 11%: new entries stopped", key="dd-now")
    made.killed()
    for now, more in (("2026-12-26 11:00", False), (f"{NEXT} 08:40", True)):
        m = brief.evening(made.paths, None, ny(now))
        assert m.title.startswith("Thu 24 Dec") and "Nothing needs you" not in m.text and m.at == ny(now)
        assert "The kill switch is on" in m.text and "POST_CLOSE raised ValueError." in m.text
        assert ("Portfolio drawdown 11%" in m.text) is more


CHECKS = [name for name, _ in brief.HEALTH]


@pytest.mark.parametrize("name", CHECKS)
def test_a_look_at_the_lab_that_fails_is_said_and_hides_no_other(made, monkeypatch, name):
    def broken(look):
        raise PermissionError("planted")
    made.healthy()
    made.killed()
    monkeypatch.setattr(brief, "HEALTH", tuple((n, broken if n == name else f) for n, f in brief.HEALTH))
    m = made.evening()
    assert f"The lab's {name} could not be checked (PermissionError)." in m.text.split("Needs you:")[1] and m.level == "ERROR"
    assert ("The kill switch is on" in m.text) is (name != "kill switch")


def test_a_price_check_record_nobody_can_read_hides_nothing(made):
    made.healthy()
    made.killed()
    path = made.paths.reports / "ops" / "price-check.jsonl"
    path.unlink()
    path.mkdir()                                                        # opening it is an error
    m = made.evening()
    assert "The kill switch is on" in m.text and "record of the price check could not be checked" in m.text


@pytest.mark.parametrize("change, said", [
    (lambda m: m.log("backup.log", "2026-12-21T21:30:03-08:00 OK /x/2026-12-21 (lab.db ok)",
                     "2026-12-23T21:30:03-08:00 FAILED /x/2026-12-23 (lab.db error)"), "The last complete backup is from 21 Dec."),
    (lambda m: (m.paths.logs / "backup.log").unlink(), "No complete backup is on record."),
    (lambda m: m.log("unsent.jsonl", '{"first_tried": "2026-12-24T18:00:00+00:00"}', "half a li",
                     '{"first_tried": "2026-12-24T19:00:00+00:00"}', '{"first_tried": "2026-12-24T21:00:00+00:00"}'),
     "Discord has not taken 2 earlier messages (var/logs/unsent.jsonl)."),
    (lambda m: m.compared({"at": "2026-12-19T05:31:00+00:00", "gaps": [], "new": []}),
     "The nightly comparison with the second price source has not run for 5 days."),
    (lambda m: m.compared(), "The nightly comparison with the second price source has never run.")])
def test_a_job_that_stopped_in_silence_is_told(made, change, said):
    made.healthy()
    assert "Nothing needs you." in made.evening().text and "Went wrong" not in made.evening().text
    change(made)
    m = made.evening()
    assert f"Went wrong: {said}" in m.text and m.level == "WARNING"


def test_the_machines_own_state_is_part_of_a_message_about_now(lab, monkeypatch):  # noqa: F811
    from qlab.live import cli_live
    from qlab.research import promote
    write_cache(end=THU)
    look = brief._look(lab.paths, THU, ny(f"{THU} 16:26"), "evening", None)
    assert look.live
    monkeypatch.setattr(cli_live, "_scheduler_line", lambda: "launchd job installed and loaded")
    monkeypatch.setattr(cli_live, "_data_line", lambda settings, expected: f"  data through: {expected} (current)")
    monkeypatch.setattr(promote, "frozen_report", lambda path=None: {H4: "unchanged since promotion"})
    monkeypatch.setattr(brief.shutil, "disk_usage", lambda p: type("U", (), {"free": 9.0e9})())
    (lab.paths.logs / "backup.log").write_text(f"{WED}T21:30:03-08:00 OK /x/{WED} (lab.db ok)\n")
    (lab.paths.reports / "ops").mkdir(parents=True, exist_ok=True)
    (lab.paths.reports / "ops" / "price-check.jsonl").write_text('{"at": "2026-12-24T05:31:00+00:00"}\n')
    assert brief._machine(look) == []
    lab.paths.kill_file.parent.mkdir(parents=True, exist_ok=True)
    lab.paths.kill_file.write_text("x")
    monkeypatch.setattr(cli_live, "_scheduler_line", lambda: "launchd job NOT loaded")
    monkeypatch.setattr(cli_live, "_data_line", lambda settings, expected: "  data through: 2026-12-22 (BEHIND: IEF)")
    monkeypatch.setattr(promote, "frozen_report", lambda path=None: {H4: "CHANGED", f"{H4}_coin": "CHANGED"})
    monkeypatch.setattr(brief.shutil, "disk_usage", lambda p: type("U", (), {"free": 2.2e9})())
    items = brief._machine(look)
    text = " ".join(i.text for i in items)
    for words in ("kill switch is on", "rule code of H004 changed", "scheduler is not loaded", "22 Dec (BEHIND: IEF)",
                  "2.2 GB free"):
        assert words in text, words
    assert brief._level(items) == "ERROR"
    assert brief._machine(brief._look(lab.paths, WED, ny(f"{THU} 16:26"), "evening", None)) == []      # a past day


def test_a_quiet_scheduler_is_told():
    at = ny(f"{THU} 16:26")
    assert brief._tick("2026-12-24T21:20:00+00:00", at) == []
    assert "not run for 26 minutes" in brief._tick("2026-12-24T21:00:00+00:00", at)[0].text
    assert "never run" in brief._tick(None, at)[0].text


def test_the_age_of_the_last_tick_is_looked_at(made, monkeypatch):
    monkeypatch.setattr(brief, "_tick", TICK)
    assert "The lab's scheduler has never run." in made.evening().text
    st = made.state()
    st.set_flag("last_tick", f"{THU}T21:24:00+00:00")
    st.close()
    assert "scheduler" not in made.evening().text and "scheduler" not in made.evening(WED, f"{THU} 16:26").text


# --------------------------------------------------------------------------------------------- when it is sent
def test_one_message_of_each_kind_for_a_session(made):
    no = lambda kind, now: brief.not_now(kind, made.paths, ny(now))              # noqa: E731
    made.said()
    assert no("evening", f"{WED} 16:19").startswith("Today's close is booked from 16:20")
    assert no("evening", f"{WED} 16:26") is None and no("evening", f"{THU} 13:20") is None
    assert no("morning", f"{THU} 09:29") is None and no("morning", f"{THU} 08:40") is None
    assert no("morning", f"{THU} 08:39") == no("morning", f"{THU} 00:05") == (
        "The morning message is made from 08:40 New York time, when the decision for the open is due.")
    assert no("morning", f"{THU} 09:30") == "The market has opened: the evening message covers today."
    assert no("morning", "2026-12-25 08:46") == "The market is closed today; the next session is Mon 28 Dec."
    made.said(("2026-12-24T13:46+00:00", "morning"), ("2026-12-24T21:26+00:00", "evening"))
    assert "already sent" in no("evening", f"{THU} 17:00") and "already sent" in no("morning", f"{THU} 09:00")
    assert no("evening", "2026-12-25 16:26") == ("The market is closed today. The evening message for Thu 24 Dec was "
                                                 "already sent (24 Dec, 16:26 New York time).")
    assert brief.not_now("evening", made.paths, ny(f"{THU} 17:00"), again=True) is None
    assert no("evening", f"{NEXT} 16:26") is None and no("morning", f"{NEXT} 08:46") is None


def test_an_evening_message_the_mac_slept_through_is_sent_late_and_about_its_own_day(made):
    made.said(("2026-12-24T13:46+00:00", "morning"))
    for late in (f"{THU} 23:00", "2026-12-26 11:00", f"{NEXT} 08:40"):
        assert brief.not_now("evening", made.paths, ny(late)) is None
        assert brief.evening(made.paths, None, ny(late)).title.startswith("Thu 24 Dec")


def test_a_message_is_recorded_and_sent_once(made):
    made.said(("2026-12-24T13:46+00:00", "morning"))
    m = made.evening()
    notifier = Notifier(made.paths, env={})                                       # no address: it stays in the local log
    res = brief.record("evening", m, made.paths, notifier)
    assert res["delivered"] is False
    text = brief.notes_file(made.paths).read_text()
    assert text.count("evening [INFO] (PAPER)") == 1 and m.title in text and m.text in text
    assert [k for _, k in brief.recorded(made.paths)] == ["morning", "evening"]
    (line,) = [json.loads(x) for x in made.paths.notifications.read_text().splitlines()]
    embed = line["payload"]["embeds"][0]
    assert line["payload"]["content"] == f"[PAPER] INFO: {m.title}" and embed["title"] == m.title
    assert embed["description"] == m.text                                          # nothing cut off


def test_a_message_is_sent_once(made):
    to = Sends()
    code, said = brief.send("evening", made.paths, ny(f"{THU} 16:26"), notifier=to)
    assert code == 0 and said.endswith("(sent to Discord)") and len(to.sent) == 1
    code, said = brief.send("evening", made.paths, ny(f"{THU} 16:40"), notifier=to)
    assert code == 0 and "already sent" in said and len(to.sent) == 1
    code, said = brief.send("evening", made.paths, ny(f"{THU} 16:40"), again=True, notifier=to)
    assert code == 0 and len(to.sent) == 2


def test_two_sendings_at_once_send_one(made, monkeypatch):
    real, to, codes = brief.evening, Sends(), []

    def slow(*a, **k):
        time.sleep(0.3)
        return real(*a, **k)
    monkeypatch.setattr(brief, "evening", slow)
    runs = [threading.Thread(target=lambda: codes.append(brief.send("evening", made.paths, ny(f"{THU} 16:26"), notifier=to)))
            for _ in range(2)]
    for r in runs:
        r.start()
    for r in runs:
        r.join()
    assert len(to.sent) == 1 and brief.notes_file(made.paths).read_text().count("evening [") == 1
    assert [c for c, _ in codes] == [0, 0] and sum("already sent" in said for _, said in codes) == 1


def test_a_message_waits_for_a_bot_that_is_still_at_it_and_not_for_ever(made):
    unbooked(made)
    to = Sends()
    code, said = brief.send("evening", made.paths, ny(f"{THU} 13:21"), notifier=to)
    assert code == 0 and not to.sent and not brief.recorded(made.paths)
    assert said == ("Not sent yet: D09 may still be working on the close. Run this again in five minutes; from 13:35 New "
                    "York time it is sent as it stands.")
    code, said = brief.send("evening", made.paths, ny(f"{THU} 13:35"), notifier=to)
    assert code == 0 and "D09: today's close is not booked." in to.sent[0][2]


@pytest.mark.parametrize("answer, code, words", [
    ({"delivered": False, "kept": True, "status": None, "attempts": 3}, 0, "the tick offers it again every two minutes"),
    ({"delivered": False, "status": 404}, 1, "NOT sent: Discord refused it, HTTP 404"),
    ({"delivered": False, "status": None, "attempts": 0}, 1, "NOT sent: no Discord address")])
def test_a_message_discord_did_not_take_is_no_success(made, answer, code, words):
    got, said = brief.send("evening", made.paths, ny(f"{THU} 16:26"), notifier=Sends(**answer))
    assert got == code and words in said


def test_a_note_that_cannot_be_written_does_not_stop_the_sending(made):
    brief.notes_file(made.paths).mkdir(parents=True)                                       # opening it is an error
    made.healthy()
    to = Sends()
    m = made.evening()
    assert "The lab's notes could not be checked (IsADirectoryError)." in m.text
    res = brief.record("evening", m, made.paths, to)
    assert res["unnoted"] == "IsADirectoryError" and to.sent == [(m.level, m.title, m.text)]


def test_the_sender_says_that_the_note_is_missing(made, monkeypatch):
    monkeypatch.setattr(brief, "record", lambda *a: {"delivered": True, "kept": False, "unnoted": "OSError"})
    code, said = brief.send("evening", made.paths, ny(f"{THU} 16:26"))
    assert code == 1 and "sent to Discord; NOT recorded in notes.md (OSError), so a second run would send it again" in said


@pytest.mark.parametrize("status, kept", [(404, False), (400, False), (429, True), (503, True), (None, True), (204, False)])
def test_the_notifier_says_whether_the_tick_will_offer_it_again(lab, status, kept):  # noqa: F811
    def post(*a, **k):
        if status is None:
            raise OSError("no network")
        return SimpleNamespace(status_code=status, headers={}, json=lambda: {"retry_after": 0})
    n = Notifier(lab.paths, env={"DISCORD_WEBHOOK_URL": "https://discord.com/api/webhooks/1/made-up"}, post=post,
                 sleep=lambda s: None)
    res = n.send("INFO", "t", "b")
    assert (res["delivered"], res["kept"]) == (status == 204, kept) and (lab.paths.logs / "unsent.jsonl").exists() is kept


def test_the_command_prints_without_writing_and_sends_only_the_latest(made, capsys, monkeypatch):
    from qlab import cli
    before = {p: p.stat().st_mtime_ns for p in made.paths.root.rglob("*") if p.is_file()}
    assert cli.main(["brief", "--date", WED]) == 0
    out = capsys.readouterr().out
    assert "Wed 23 Dec" in out and "recorded" not in out
    assert {p: p.stat().st_mtime_ns for p in made.paths.root.rglob("*") if p.is_file() and not p.name.endswith(
        ("-shm", "-wal"))} == {p: t for p, t in before.items() if not p.name.endswith(("-shm", "-wal"))}
    assert cli.main(["brief", "--date", WED, "--send"]) == 2
    asked = []
    monkeypatch.setattr(brief, "send", lambda kind, paths, now, again: asked.append((kind, again)) or (1, "NOT sent"))
    assert cli.main(["brief", "--send"]) == 1 and cli.main(["brief", "--send", "--kind", "morning", "--again"]) == 1
    assert asked == [("evening", False), ("morning", True)] and capsys.readouterr().out.strip().endswith("NOT sent")


@pytest.mark.parametrize("date, words", [("24 Dezember", "is no date"), ("2026-11-26", "The market is closed on 2026-11-26"),
                                         ("2099-12-24", "is not over yet")])
def test_a_date_that_can_not_be_shown_is_refused_in_words(made, capsys, date, words):
    from qlab import cli
    assert cli.main(["brief", "--date", date]) == 2 and words in capsys.readouterr().out


def test_the_real_settings_name_the_bots_the_table_shows():
    paths = brief.Paths.live()
    assert paths.root == config.ROOT
    assert brief._fund_names(paths) == ["H004", "H007"] and brief._stock_names(paths) == ["D09"]
    assert brief._card_names(paths) == ["O01", "O02"]
    assert np.all([len(n) <= 5 for n in (*brief._fund_names(paths), *brief._stock_names(paths), *brief._card_names(paths))])
    assert cal.is_early_close(THU)
