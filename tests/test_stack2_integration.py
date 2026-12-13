"""Stack 2 (card H043), the lead's integration checks: the fund runner refuses a long-short card's lockbox before
anything is recorded, and a long-short report keeps its own page when the fund runner re-renders it (G10).
Made-up data only. PAPER research."""
from __future__ import annotations

import sqlite3

import pytest

from qlab import config
from qlab.research import cards, ls_runner, runner


def test_the_lockbox_of_a_long_short_card_is_refused_before_anything_is_recorded(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "lab.db")
    monkeypatch.setattr(config, "RESEARCH", tmp_path / "research")
    card = cards.Card(tmp_path / "T043.md", {"id": "T043", "title": "toy", "family": "f", "status": "CARD",
                                              "novelty": "none", "strategy": "ls_stock_stack", "params": {},
                                              "null": "custom", "t_hurdle": 3.0, "engine": "stocks_ls"}, "body")
    monkeypatch.setattr(cards, "find", lambda hyp_id: card)
    with pytest.raises(runner.PipelineError, match="no long-short lockbox path exists yet"):
        runner.run_lockbox("T043")
    if (tmp_path / "lab.db").exists():
        con = sqlite3.connect(tmp_path / "lab.db")
        try:
            assert con.execute("SELECT COUNT(*) FROM lockbox_access").fetchone() == (0,)
        except sqlite3.OperationalError:
            pass                                    # no table at all: nothing was recorded
        finally:
            con.close()


def test_a_long_short_report_is_rendered_by_its_own_page(monkeypatch):
    seen = []
    monkeypatch.setattr(ls_runner, "render_markdown", lambda r: seen.append(r) or "LS PAGE")
    assert runner.render_markdown({"engine": "stocks_ls", "id": "T043"}) == "LS PAGE"
    assert seen == [{"engine": "stocks_ls", "id": "T043"}]
