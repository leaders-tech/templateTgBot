"""Test runtime configuration and webhook helpers.

Edit this file when startup mode or webhook setup behavior changes.
Copy a test pattern here when adding another runtime branch.
"""

from __future__ import annotations

import json

import pytest
from aiohttp.test_utils import make_mocked_request

from tgbot.config import Settings, load_settings
from tgbot.main import choose_runtime
from tgbot.web import create_web_app, health, set_webhook_if_needed


class FakeBot:
    def __init__(self) -> None:
        self.webhook_url = None

    async def set_webhook(self, url: str) -> None:
        self.webhook_url = url


def test_dev_mode_chooses_polling(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_MODE", "dev")
    monkeypatch.setenv("BOT_TOKEN", "123456:test-token")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "bot.sqlite3"))

    settings = load_settings(env_file=None)

    assert choose_runtime(settings) == "polling"


def test_prod_mode_builds_webhook_url(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_MODE", "prod")
    monkeypatch.setenv("BOT_TOKEN", "123456:test-token")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "bot.sqlite3"))
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://example.com/")
    monkeypatch.setenv("WEBHOOK_SECRET", "secret-path")

    settings = load_settings(env_file=None)

    assert choose_runtime(settings) == "webhook"
    assert settings.webhook_path == "/telegram/secret-path"
    assert settings.webhook_url == "https://example.com/telegram/secret-path"


def test_prod_mode_allows_missing_public_base_url(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_MODE", "prod")
    monkeypatch.setenv("BOT_TOKEN", "123456:test-token")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "bot.sqlite3"))
    monkeypatch.delenv("PUBLIC_BASE_URL", raising=False)
    monkeypatch.setenv("WEBHOOK_SECRET", "secret-path")

    settings = load_settings(env_file=None)

    assert choose_runtime(settings) == "webhook"
    assert settings.public_base_url is None


def test_prod_mode_rejects_placeholder_token(tmp_path, monkeypatch):
    monkeypatch.setenv("APP_MODE", "prod")
    monkeypatch.setenv("BOT_TOKEN", "123456:replace-this-token")
    monkeypatch.setenv("DB_PATH", str(tmp_path / "bot.sqlite3"))
    monkeypatch.setenv("PUBLIC_BASE_URL", "https://example.com")
    monkeypatch.setenv("WEBHOOK_SECRET", "secret-path")
    monkeypatch.setenv("SKIP_TELEGRAM_WEBHOOK_SETUP", "1")

    with pytest.raises(ValueError, match="BOT_TOKEN"):
        load_settings(env_file=None)


async def test_health_returns_ok(tmp_path):
    settings = Settings(
        mode="test",
        bot_token="123456:test-token",
        db_path=tmp_path / "bot.sqlite3",
        app_host="127.0.0.1",
        app_port=8080,
        public_base_url="http://127.0.0.1:8080",
        webhook_secret="test-secret",
    )
    app = create_web_app(settings, register_webhook=False)
    request = make_mocked_request("GET", "/health", app=app)

    response = await health(request)

    assert response.status == 200
    assert json.loads(response.text) == {"status": "ok"}


def test_webhook_request_handler_receives_db_dependency(tmp_path, monkeypatch, db):
    settings = Settings(
        mode="prod",
        bot_token="123456:test-token",
        db_path=tmp_path / "bot.sqlite3",
        app_host="127.0.0.1",
        app_port=8080,
        public_base_url="https://example.com",
        webhook_secret="secret",
        skip_telegram_webhook_setup=True,
    )
    captured_kwargs: dict[str, object] = {}

    class FakeRequestHandler:
        def __init__(self, **kwargs: object) -> None:
            captured_kwargs.update(kwargs)

        def register(self, _app: object, path: str) -> None:
            captured_kwargs["path"] = path

    monkeypatch.setattr("tgbot.web.SimpleRequestHandler", FakeRequestHandler)

    create_web_app(settings, db=db, bot=FakeBot())

    assert captured_kwargs["db"] is db
    assert captured_kwargs["path"] == "/telegram/secret"


async def test_webhook_setup_can_be_skipped(tmp_path):
    settings = Settings(
        mode="prod",
        bot_token="123456:test-token",
        db_path=tmp_path / "bot.sqlite3",
        app_host="127.0.0.1",
        app_port=8080,
        public_base_url="https://example.com",
        webhook_secret="secret",
        skip_telegram_webhook_setup=True,
    )
    bot = FakeBot()

    did_set = await set_webhook_if_needed(bot, settings)

    assert did_set is False
    assert bot.webhook_url is None


async def test_webhook_setup_is_skipped_without_public_base_url(tmp_path, caplog):
    settings = Settings(
        mode="prod",
        bot_token="123456:test-token",
        db_path=tmp_path / "bot.sqlite3",
        app_host="127.0.0.1",
        app_port=8080,
        public_base_url=None,
        webhook_secret="secret",
    )
    bot = FakeBot()

    did_set = await set_webhook_if_needed(bot, settings)

    assert did_set is False
    assert bot.webhook_url is None
    assert "PUBLIC_BASE_URL is not set" in caplog.text


async def test_webhook_setup_sets_expected_url(tmp_path):
    settings = Settings(
        mode="prod",
        bot_token="123456:test-token",
        db_path=tmp_path / "bot.sqlite3",
        app_host="127.0.0.1",
        app_port=8080,
        public_base_url="https://example.com",
        webhook_secret="secret",
    )
    bot = FakeBot()

    did_set = await set_webhook_if_needed(bot, settings)

    assert did_set is True
    assert bot.webhook_url == "https://example.com/telegram/secret"
