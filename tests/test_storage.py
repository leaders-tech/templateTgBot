"""Test SQLite-backed aiogram FSM storage.

Edit this file when FSM storage behavior changes.
Copy a test pattern here when adding another storage edge case.
"""

import json

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import StorageKey

from tgbot.storage import SQLiteStorage


BOT_ID = 42
CHAT_ID = -100123456789
USER_ID = 12345678
DESTINY = "default"


def make_storage_key(*, user_id: int = USER_ID, destiny: str = DESTINY) -> StorageKey:
    return StorageKey(
        bot_id=BOT_ID,
        chat_id=CHAT_ID,
        user_id=user_id,
        destiny=destiny,
    )


async def test_init_creates_fsm_table(db):
    SQLiteStorage(db)

    row = db.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'bot_fsm'").fetchone()

    assert row is not None


async def test_set_get_state(db):
    storage = SQLiteStorage(db)
    key = make_storage_key()

    assert await storage.get_state(key) is None

    await storage.set_state(key, "test_state")
    assert await storage.get_state(key) == "test_state"

    await storage.set_state(key, State("another_state"))
    assert await storage.get_state(key) == "@:another_state"

    await storage.set_state(key, None)
    assert await storage.get_state(key) is None


async def test_set_get_data(db):
    storage = SQLiteStorage(db)
    key = make_storage_key()
    test_data = {"user_name": "Alice", "points": 100, "nested": {"key": "val"}}

    assert await storage.get_data(key) == {}

    await storage.set_data(key, test_data)

    assert await storage.get_data(key) == test_data

    await storage.set_data(key, {})
    assert await storage.get_data(key) == {}


async def test_clear_sequence_removes_empty_fsm_row(db):
    storage = SQLiteStorage(db)
    key = make_storage_key()

    await storage.set_state(key, "test_state")
    await storage.set_data(key, {"draft": "hello"})
    await storage.set_state(key, None)
    await storage.set_data(key, {})

    row = db.conn.execute("SELECT key FROM bot_fsm").fetchone()
    assert row is None


async def test_empty_data_keeps_active_state_row(db):
    storage = SQLiteStorage(db)
    key = make_storage_key()

    await storage.set_state(key, "test_state")
    await storage.set_data(key, {})

    assert await storage.get_state(key) == "test_state"
    assert await storage.get_data(key) == {}


async def test_data_is_stored_as_binary_json(db):
    storage = SQLiteStorage(db)
    key = make_storage_key()
    test_data = {"foo": "bar"}

    await storage.set_data(key, test_data)

    row = db.conn.execute("SELECT data FROM bot_fsm LIMIT 1").fetchone()
    blob_data = row["data"]

    assert isinstance(blob_data, bytes)
    assert json.loads(blob_data.decode("utf-8")) == test_data


async def test_update_data(db):
    storage = SQLiteStorage(db)
    key = make_storage_key()

    await storage.set_data(key, {"a": 1})
    updated = await storage.update_data(key, {"b": 2})

    assert updated == {"a": 1, "b": 2}
    assert await storage.get_data(key) == {"a": 1, "b": 2}


async def test_key_isolation(db):
    storage = SQLiteStorage(db)
    first_key = make_storage_key()
    second_key = make_storage_key(user_id=-999)

    await storage.set_state(first_key, "state_1")
    await storage.set_state(second_key, "state_2")

    assert await storage.get_state(first_key) == "state_1"
    assert await storage.get_state(second_key) == "state_2"


async def test_destiny_isolation(db):
    storage = SQLiteStorage(db)
    main_key = make_storage_key()
    scene_key = make_storage_key(destiny="scenes_history")

    await storage.set_data(main_key, {"main": True})
    await storage.set_data(scene_key, {"history": [1, 2, 3]})

    assert await storage.get_data(main_key) == {"main": True}
    assert await storage.get_data(scene_key) == {"history": [1, 2, 3]}


async def test_close_does_not_close_shared_connection(db):
    storage = SQLiteStorage(db)

    await storage.close()

    row = db.conn.execute("SELECT 1 AS value").fetchone()
    assert row["value"] == 1


async def test_close_is_safe_after_db_disconnect(db):
    storage = SQLiteStorage(db)

    db.close()

    await storage.close()
