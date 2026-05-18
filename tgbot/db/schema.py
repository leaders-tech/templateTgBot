"""Create SQLite tables used by the template bot.

Edit this file when tables or indexes change.
Copy an existing table block here when adding another small persisted feature.
"""

from __future__ import annotations

import sqlite3
from typing import Protocol


class HasConnection(Protocol):
    @property
    def conn(self) -> sqlite3.Connection: ...


def ensure_fsm_table(db: HasConnection) -> None:
    db.conn.execute(
        """
        CREATE TABLE IF NOT EXISTS bot_fsm (
            key TEXT PRIMARY KEY,
            state TEXT,
            data BLOB NOT NULL,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    db.conn.commit()


def ensure_schema(db: HasConnection) -> None:
    ensure_fsm_table(db)
    db.conn.execute(
        """
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            telegram_user_id INTEGER NOT NULL,
            text TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    db.conn.execute(
        """
        CREATE INDEX IF NOT EXISTS idx_notes_user_created
        ON notes (telegram_user_id, created_at DESC, id DESC)
        """
    )
    db.conn.commit()
