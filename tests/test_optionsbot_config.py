"""config/optionsbot.yaml (research/drafts/options-1/SPEC.md section 12): the cards' params exactly, the kill numbers
of the cards' tables, the books in the order of section 1, the behaviour fingerprints sealed and unchanged, and a file
the bot does not understand refused."""
from __future__ import annotations

from datetime import date

import pytest
import yaml

from qlab.optionsbot.config import OptionsBotConfigError, load, parse
from qlab.optionsbot.fingerprint import behaviour_sha, trades_in_set

from .optionsbot_fixtures import CONFIG, ROOT, FakeMarket, make_bot

CARDS = {"O01": ROOT / "research/drafts/options-1/O01-weekly-cash-secured-put.md",
         "O02": ROOT / "research/drafts/options-1/O02-one-session-put.md"}


def _header(card_id: str) -> dict:
    return yaml.safe_load(CARDS[card_id].read_text().split("---", 2)[1])


def test_the_configuration_is_the_cards_exactly():
    cfg = load(CONFIG)
    assert cfg.stage == "shadow" and cfg.first_session == date(2026, 12, 7) and cfg.feed == "indicative"
    assert [c.id for c in cfg.cards] == ["O01", "O02"]
    raw = yaml.safe_load(CONFIG.read_text())
    for card in cfg.cards:
        head = _header(card.id)
        assert card.matches and card.mismatch is None
        assert card.params == head["params"] and card.config_params == head["params"]
        item = next(x for x in raw["cards"] if x["id"] == card.id)
        assert item["params"] == head["params"]                                  # what the file says, exactly
        assert card.checkpoint_t == head["checkpoint_t"] and card.proven is False and card.label == "UNPROVEN"
        assert [lb for lb, _ in card.neighbors] == [n["label"] for n in head["neighbors"]]
    assert [b.book for b in cfg.books] == ["O01", "O01.n1", "O01.n2", "O01.n3", "O01.n4",
                                           "O02", "O02.n1", "O02.n2", "O02.n3", "O02.n4"]
    for b in cfg.books:
        head = _header(b.card)
        want = dict(head["params"])
        if ".n" in b.book:
            want.update(head["neighbors"][int(b.book.split(".n")[1]) - 1]["params"])
        assert b.params == want and b.kill_rules_apply == ("." not in b.book)
    assert cfg.card("O01").checkpoint_t == 2.84 and cfg.card("O02").checkpoint_t == 3.64
    # the kill numbers of the cards' "Kill rules" tables
    for cid in ("O01", "O02"):
        k = cfg.card(cid).kill
        assert k["A"] == {"flag": 0.09, "review": 0.18, "suspend": 0.27}
        assert k["C"] == {"sessions": [60.0, 252.0], "flag": [-0.04, -0.08], "review": [-0.06, -0.12]}
        assert k["X"] == {"fills": 100.0, "flag": 10.0, "review": 25.0}
    assert cfg.card("O01").kill["K"] == {"cycles": 50.0, "flag": 0.00024, "review": 0.00048}
    assert cfg.card("O02").kill["K"] == {"cycles": 50.0, "flag": 0.000048, "review": 0.000095}


def test_the_behaviour_fingerprints_are_sealed_and_unchanged():
    """As tests/test_promoted_frozen.py does for the fund bots: if decide's behaviour changes, this fails, and the
    live bot sells nothing new until a new version is sealed on purpose."""
    cfg = load(CONFIG)
    for card in cfg.cards:
        assert card.fingerprint and len(card.fingerprint) == 16
        assert behaviour_sha(card.params, card.neighbors) == card.fingerprint, card.id
        n = trades_in_set(card.params, card.neighbors)
        assert n["sale"] > 20 and n["buy"] > 20 and n["problems"] > 0             # the made-up set really trades


def _raw() -> dict:
    return yaml.safe_load(CONFIG.read_text())


@pytest.mark.parametrize("change, match", [
    (lambda r: r.update(stage="paper"), "stage"),
    (lambda r: r.update(feed="opra"), "feed"),
    (lambda r: r.update(orders=True), "unknown keys"),
    (lambda r: r.update(first_session="2026-12-06"), "not a session"),
    (lambda r: r.pop("first_session"), "first_session is missing"),
    (lambda r: r["cards"][0].update(orders=True), "unknown keys in card O01"),
    (lambda r: r["cards"][0].pop("kill"), "kill"),
    (lambda r: r["cards"][0]["kill"].pop("K"), "kill"),
    (lambda r: r["cards"][0]["kill"]["A"].pop("suspend"), "kill rule A"),
    (lambda r: r["cards"][0]["kill"]["C"].update(flag=[-0.04]), "kill rule C"),
    (lambda r: r["cards"][0].update(card="research/drafts/options-1/O09-missing.md"), "does not exist"),
    (lambda r: r["cards"][0].update(card=str(CARDS["O02"])), "is card O02"),
    (lambda r: r["cards"][1].update(id="O01"), "distinct"),
    (lambda r: r["cards"][0].pop("checkpoint_t"), "checkpoint_t is missing"),
])
def test_a_file_the_bot_does_not_understand_is_refused(change, match):
    raw = _raw()
    change(raw)
    with pytest.raises(OptionsBotConfigError, match=match):
        parse(raw)


def test_params_that_differ_from_the_card_are_not_an_error_but_sell_nothing_new(tmp_path):
    raw = _raw()
    raw["cards"][0]["params"]["moneyness"] = 0.01
    raw["cards"][1]["checkpoint_t"] = 3.0
    cfg = parse(raw)
    o01, o02 = cfg.cards
    assert not o01.matches and "moneyness" in o01.mismatch
    assert not o02.matches and "checkpoint_t 3 differs" in o02.mismatch
    assert o01.params["moneyness"] == 0.0 and cfg.book("O01").params["moneyness"] == 0.0   # the card's rules run
    assert o02.checkpoint_t == 3.64


def test_no_file_means_no_books_and_an_idle_bot(tmp_path):
    cfg = load(tmp_path / "optionsbot.yaml")
    assert cfg.books == () and cfg.cards == ()
    bot, m, note = make_bot(tmp_path / "b", FakeMarket(), cfg=cfg)
    try:
        assert bot.plan("2026-12-11 15:50") == []
        assert bot.run_due("2026-12-11 15:50")["idle"] is True and m.calls == []
    finally:
        bot.close()
    bad = tmp_path / "bad.yaml"
    bad.write_text("stage: [unclosed")
    with pytest.raises(OptionsBotConfigError, match="not valid YAML"):
        load(bad)
