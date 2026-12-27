"""SQLite persistence for the Windows-owned deck configuration."""
from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from threading import RLock

from deck_schema import DeckConfig, starter_config

APP_DIR = Path(os.environ.get("LOCALAPPDATA", str(Path.home()))) / "PUBGDeck"
DB_PATH = APP_DIR / "deck.sqlite3"


class DeckStorage:
    def __init__(self, db_path: Path = DB_PATH):
        self.db_path = Path(db_path)
        self._lock = RLock()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS deck_config (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    revision INTEGER NOT NULL,
                    config_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            row = db.execute("SELECT id FROM deck_config WHERE id = 1").fetchone()
            if row is None:
                self.save(starter_config())

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.db_path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def load(self) -> DeckConfig:
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT config_json FROM deck_config WHERE id = 1"
            ).fetchone()
            if row is None:
                config = starter_config()
                self.save(config)
                return config
            return DeckConfig.model_validate_json(row["config_json"])

    def save(self, config: DeckConfig) -> DeckConfig:
        """Persist a validated full snapshot and increment its revision."""
        with self._lock, self._connect() as db:
            row = db.execute(
                "SELECT revision FROM deck_config WHERE id = 1"
            ).fetchone()
            next_revision = (row["revision"] + 1) if row else max(1, config.revision)
            snapshot = config.model_copy(update={"revision": next_revision})
            payload = snapshot.model_dump_json()
            db.execute(
                """INSERT INTO deck_config (id, revision, config_json, updated_at)
                   VALUES (1, ?, ?, CURRENT_TIMESTAMP)
                   ON CONFLICT(id) DO UPDATE SET
                     revision=excluded.revision,
                     config_json=excluded.config_json,
                     updated_at=CURRENT_TIMESTAMP""",
                (next_revision, payload),
            )
            return snapshot

    def export_json(self) -> str:
        return json.dumps(self.load().model_dump(mode="json"), ensure_ascii=False, indent=2)
