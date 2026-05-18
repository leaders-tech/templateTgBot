"""Open and own the shared SQLite connection.

Edit this file when database connection pragmas or lifecycle rules change.
Do not copy this file. Add table-specific code in sibling db modules.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from tgbot.db.schema import ensure_schema


class SQLiteDatabase:
    """Small wrapper around one sqlite3 connection."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn

    @property
    def conn(self) -> sqlite3.Connection:
        return self._conn

    @classmethod
    def connect(cls, db_path: str | Path) -> "SQLiteDatabase":
        database = str(db_path)
        if database != ":memory:":
            Path(database).parent.mkdir(parents=True, exist_ok=True)

        conn = sqlite3.connect(database, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        if database != ":memory:":
            conn.execute("PRAGMA journal_mode = WAL")

        db = cls(conn)
        ensure_schema(db)
        return db

    def close(self) -> None:
        self._conn.close()
