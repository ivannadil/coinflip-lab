"""`qlab note`: what the check-ins write ends up in the notes file and the notification unchanged.

On 2026-11-25 an evening note came out as ",029.77" instead of "$10,029.77": the text was
passed inside double quotes and the shell expanded "$10". The check-ins now pass the text on
standard input (`--text -`) through a quoted heredoc. Nothing here reaches the real webhook.
"""
import io
import sys
import types

import pytest

from qlab import cli, config
from qlab.live import cli_live  # noqa: F401 - imported before the fake below, so it keeps the real Notifier
from qlab.live import paths as paths_mod
from qlab.notify import discord

TEXT = "Paper equity is $10,029.77; H004's pick was SPY."


@pytest.fixture
def sent(tmp_path, monkeypatch):
    calls = []

    class FakeNotifier:
        def __init__(self, *a, **kw):
            pass

        def send(self, severity, title, body):
            calls.append((severity, title, body))
            return {"delivered": False}

    monkeypatch.setattr(config, "REPORTS", tmp_path)
    monkeypatch.setattr(discord, "Notifier", FakeNotifier)
    monkeypatch.setattr(paths_mod.Paths, "live", staticmethod(lambda: types.SimpleNamespace(ensure=lambda: None)))
    return calls


def test_note_from_standard_input_keeps_dollar_signs_and_apostrophes(tmp_path, monkeypatch, sent):
    monkeypatch.setattr(sys, "stdin", io.StringIO(TEXT + "\n"))
    assert cli.main(["note", "--kind", "evening", "--text", "-"]) == 0
    assert TEXT in (tmp_path / "ops" / "notes.md").read_text()
    assert sent == [("INFO", "Evening note", TEXT)]


def test_note_given_as_an_argument_still_works(tmp_path, sent):
    assert cli.main(["note", "--kind", "morning", "--level", "WARNING", "--text", TEXT]) == 0
    assert TEXT in (tmp_path / "ops" / "notes.md").read_text()
    assert sent == [("WARNING", "Morning note", TEXT)]


def test_an_empty_note_is_refused_and_nothing_is_written(tmp_path, monkeypatch, sent):
    monkeypatch.setattr(sys, "stdin", io.StringIO("   \n"))
    assert cli.main(["note", "--text", "-"]) == 2
    assert not (tmp_path / "ops" / "notes.md").exists() and sent == []
