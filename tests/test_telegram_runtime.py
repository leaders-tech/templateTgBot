"""Test polling and webhook runtimes against a local Telegram-like API.

Edit this file when runtime entrypoints or Telegram API wiring changes.
Copy this pattern only for tests that need real aiogram HTTP behavior.
"""

from __future__ import annotations

import asyncio
from contextlib import suppress

import pytest
from aiohttp.test_utils import TestClient, TestServer

import tgbot.polling
from tgbot.bot import create_dispatcher
from tgbot.config import Settings
from tgbot.db.connection import SQLiteDatabase
from tgbot.db.notes import list_notes
from tgbot.web import create_web_app

from tests.support.fake_telegram import FakeTelegramServer


@pytest.fixture
async def fake_telegram() -> FakeTelegramServer:
    server = FakeTelegramServer()
    await server.start()
    try:
        yield server
    finally:
        await server.close()


async def test_polling_runtime_uses_telegram_api_and_saves_notes(tmp_path, monkeypatch, fake_telegram):
    settings = Settings(
        mode="dev",
        bot_token=fake_telegram.token,
        db_path=tmp_path / "polling.sqlite3",
        app_host="127.0.0.1",
        app_port=8080,
        public_base_url=None,
        webhook_secret="dev-secret",
    )
    captured = {"dispatcher": None}

    def create_test_bot(_settings: Settings):
        return fake_telegram.make_bot()

    def create_test_dispatcher(db: SQLiteDatabase):
        dispatcher = create_dispatcher(db)
        captured["dispatcher"] = dispatcher
        return dispatcher

    monkeypatch.setattr(tgbot.polling, "create_bot", create_test_bot)
    monkeypatch.setattr(tgbot.polling, "create_dispatcher", create_test_dispatcher)

    task = asyncio.create_task(tgbot.polling.run_polling(settings))

    try:
        await fake_telegram.wait_for_call("deleteWebhook")

        await fake_telegram.add_message_update("/note")
        await fake_telegram.wait_for_send_message("Send the note text")

        await fake_telegram.add_message_update("O-lo-lo!")
        await fake_telegram.wait_for_send_message("Saved note #1.")

        await fake_telegram.add_message_update("/notes")
        await fake_telegram.wait_for_send_message("O-lo-lo!")
    finally:
        dispatcher = captured["dispatcher"]
        if dispatcher is not None and not task.done():
            with suppress(RuntimeError):
                await dispatcher.stop_polling()
        if not task.done():
            task.cancel()
        with suppress(asyncio.CancelledError):
            await task

    calls = fake_telegram.calls
    methods = [call.method for call in calls]
    delete_index = methods.index("deleteWebhook")
    get_updates_index = methods.index("getUpdates")
    send_messages = fake_telegram.calls_for("sendMessage")

    database = SQLiteDatabase.connect(settings.db_path)
    try:
        notes = list_notes(database, 100)
    finally:
        database.close()

    assert delete_index < get_updates_index
    assert len(notes) == 1
    assert notes[0]["text"] == "O-lo-lo!"
    assert send_messages
    assert all("parse_mode" not in call.payload for call in send_messages)


async def test_webhook_runtime_registers_webhook_and_handles_updates(tmp_path, fake_telegram):
    settings = Settings(
        mode="prod",
        bot_token=fake_telegram.token,
        db_path=tmp_path / "webhook.sqlite3",
        app_host="127.0.0.1",
        app_port=8080,
        public_base_url="https://example.com",
        webhook_secret="secret-path",
    )
    db = SQLiteDatabase.connect(settings.db_path)
    bot = fake_telegram.make_bot()
    app = create_web_app(settings, db=db, bot=bot)
    client = TestClient(TestServer(app))

    try:
        await client.start_server()
        set_webhook_call = await fake_telegram.wait_for_call("setWebhook")

        response = await client.post(
            settings.webhook_path, json=fake_telegram.build_message_update("/note", update_id=1)
        )
        assert response.status == 200
        await fake_telegram.wait_for_send_message("Send the note text")

        response = await client.post(
            settings.webhook_path,
            json=fake_telegram.build_message_update("O-lo-lo!", update_id=2),
        )
        assert response.status == 200
        await fake_telegram.wait_for_send_message("Saved note #1.")

        response = await client.post(
            settings.webhook_path,
            json=fake_telegram.build_message_update("/notes", update_id=3),
        )
        assert response.status == 200
        await fake_telegram.wait_for_send_message("O-lo-lo!")
    finally:
        await client.close()

    send_messages = fake_telegram.calls_for("sendMessage")
    database = SQLiteDatabase.connect(settings.db_path)
    try:
        notes = list_notes(database, 100)
    finally:
        database.close()

    assert set_webhook_call.payload["url"] == "https://example.com/telegram/secret-path"
    assert len(notes) == 1
    assert notes[0]["text"] == "O-lo-lo!"
    assert send_messages
    assert all("parse_mode" not in call.payload for call in send_messages)
