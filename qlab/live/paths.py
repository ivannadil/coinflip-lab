"""Where the live side keeps its files.

Two layouts: the real paper book (var/, reports/) and a sandbox used by `replay`
and tests (var/replay/...). A replay of a past session must never write into the
real book: that record is the forward test, and it only counts if it is clean.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .. import config


@dataclass(frozen=True)
class Paths:
    root: Path
    var: Path
    logs: Path
    reports: Path
    config_dir: Path
    lab_db: Path          # research ledger (owned by qlab.research); read-only here
    sandbox: bool = False

    @property
    def paper_db(self) -> Path:
        return self.var / "paper.db"

    @property
    def kill_file(self) -> Path:
        return self.var / "KILL"

    @property
    def lock_file(self) -> Path:
        return self.var / "tick.lock"

    @property
    def notifications(self) -> Path:
        return self.logs / "notifications.jsonl"

    @property
    def tick_log(self) -> Path:
        return self.logs / "tick.log"

    @property
    def env_file(self) -> Path:
        return self.root / ".env"

    @property
    def daily_reports(self) -> Path:
        return self.reports / "daily"

    @property
    def dashboard(self) -> Path:
        return self.reports / "dashboard.html"

    @classmethod
    def live(cls) -> "Paths":
        return cls(config.ROOT, config.VAR, config.LOGS, config.REPORTS, config.ROOT / "config", config.DB_PATH)

    @classmethod
    def sandboxed(cls, name: str = "replay") -> "Paths":
        base = config.VAR / name
        return cls(config.ROOT, base, base / "logs", base / "reports", config.ROOT / "config", config.DB_PATH, True)

    def ensure(self) -> "Paths":
        for p in (self.var, self.logs, self.reports, self.daily_reports):
            p.mkdir(parents=True, exist_ok=True)
        return self
