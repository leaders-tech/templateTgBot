"""Store aiogram FSM state and data in SQLite.

Edit this file when FSM persistence behavior changes.
Copy this file only when starting another template that needs SQLite FSM storage.
"""

from __future__ import annotations

import json
from typing import Any, cast

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, DefaultKeyBuilder, KeyBuilder, StateType, StorageKey

from tgbot.db.connection import SQLiteDatabase
from tgbot.db.schema import ensure_fsm_table


class SQLiteStorage(BaseStorage):
    """SQLite-backed aiogram FSM storage."""

    def __init__(self, db: SQLiteDatabase, key_builder: KeyBuilder | None = None) -> None:
        self._db = db
        self._key_builder = key_builder or DefaultKeyBuilder(with_destiny=True)
        ensure_fsm_table(self._db)

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        record_key = self._key_builder.build(key)
        state_value = state.state if isinstance(state, State) else state

        if state_value is None:
            self._db.conn.execute(
                "UPDATE bot_fsm SET state = NULL, updated_at = CURRENT_TIMESTAMP WHERE key = ?",
                (record_key,),
            )
        else:
            self._db.conn.execute(
                """
                INSERT INTO bot_fsm (key, state, data)
                VALUES (?, ?, ?)
                ON CONFLICT(key) DO UPDATE SET
                    state = excluded.state,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (record_key, state_value, _dump_data({})),
            )
        self._db.conn.commit()

    async def get_state(self, key: StorageKey) -> str | None:
        record_key = self._key_builder.build(key)
        row = self._db.conn.execute(
            "SELECT state FROM bot_fsm WHERE key = ?",
            (record_key,),
        ).fetchone()
        return row["state"] if row is not None else None

    async def set_data(self, key: StorageKey, data: dict[str, Any]) -> None:
        record_key = self._key_builder.build(key)
        if not data:
            # FSMContext.clear() calls set_state(None) and then set_data({}); remove fully cleared rows.
            cursor = self._db.conn.execute(
                "DELETE FROM bot_fsm WHERE key = ? AND state IS NULL",
                (record_key,),
            )
            if cursor.rowcount > 0:
                self._db.conn.commit()
                return
            row = self._db.conn.execute(
                "SELECT state FROM bot_fsm WHERE key = ?",
                (record_key,),
            ).fetchone()
            if row is None:
                return
        self._db.conn.execute(
            """
            INSERT INTO bot_fsm (key, state, data)
            VALUES (?, NULL, ?)
            ON CONFLICT(key) DO UPDATE SET
                data = excluded.data,
                updated_at = CURRENT_TIMESTAMP
            """,
            (record_key, _dump_data(data)),
        )
        self._db.conn.commit()

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        record_key = self._key_builder.build(key)
        row = self._db.conn.execute(
            "SELECT data FROM bot_fsm WHERE key = ?",
            (record_key,),
        ).fetchone()
        if row is None or row["data"] is None:
            return {}
        return _load_data(row["data"])

    async def update_data(self, key: StorageKey, data: dict[str, Any]) -> dict[str, Any]:
        current_data = await self.get_data(key)
        current_data.update(data)
        await self.set_data(key, current_data)
        return current_data

    async def close(self) -> None:
        return None


def _dump_data(data: dict[str, Any]) -> bytes:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def _load_data(raw_data: bytes | str) -> dict[str, Any]:
    if isinstance(raw_data, bytes):
        raw_data = raw_data.decode("utf-8")
    return cast(dict[str, Any], json.loads(raw_data))
