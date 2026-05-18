"""Load application settings from environment variables and .env files.

Edit this file when runtime configuration changes.
Do not copy this file. Add new settings here when they affect startup or deployment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_BOT_TOKEN = "123456:replace-this-token"
DEFAULT_WEBHOOK_SECRET = "change-this-webhook-secret"


def _read_bool(value: str | None, *, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class Settings:
    mode: str
    bot_token: str
    db_path: Path
    app_host: str
    app_port: int
    public_base_url: str | None
    webhook_secret: str
    skip_telegram_webhook_setup: bool = False

    @property
    def is_prod(self) -> bool:
        return self.mode == "prod"

    @property
    def webhook_path(self) -> str:
        cleaned_secret = self.webhook_secret.strip("/")
        return f"/telegram/{cleaned_secret}"

    @property
    def webhook_url(self) -> str:
        if self.public_base_url is None:
            raise ValueError("PUBLIC_BASE_URL is required to build the Telegram webhook URL.")
        return f"{self.public_base_url.rstrip('/')}{self.webhook_path}"


def load_settings(env_file: Path | None = ROOT_DIR / ".env") -> Settings:
    if env_file is not None and env_file.exists():
        load_dotenv(env_file)

    mode = os.environ.get("APP_MODE", "dev").strip().lower()
    bot_token = os.environ.get("BOT_TOKEN", DEFAULT_BOT_TOKEN).strip()
    db_path = Path(os.environ.get("DB_PATH", "./dev.sqlite3")).expanduser()
    if not db_path.is_absolute():
        db_path = ROOT_DIR / db_path

    app_host = os.environ.get("APP_HOST", "localhost").strip()
    app_port = int(os.environ.get("APP_PORT", "8080"))
    public_base_url = os.environ.get("PUBLIC_BASE_URL")
    public_base_url = public_base_url.strip().rstrip("/") if public_base_url else None
    webhook_secret = os.environ.get("WEBHOOK_SECRET", "dev-webhook-secret").strip()
    skip_webhook_setup = _read_bool(os.environ.get("SKIP_TELEGRAM_WEBHOOK_SETUP"), default=False)

    settings = Settings(
        mode=mode,
        bot_token=bot_token,
        db_path=db_path,
        app_host=app_host,
        app_port=app_port,
        public_base_url=public_base_url,
        webhook_secret=webhook_secret,
        skip_telegram_webhook_setup=skip_webhook_setup,
    )
    validate_settings(settings)
    return settings


def validate_settings(settings: Settings) -> None:
    if settings.mode not in {"dev", "prod", "test"}:
        raise ValueError("APP_MODE must be dev, prod, or test.")
    if not settings.bot_token:
        raise ValueError("BOT_TOKEN is missing. Set it in .env or deployment settings.")
    if settings.is_prod:
        if settings.bot_token == DEFAULT_BOT_TOKEN:
            raise ValueError("BOT_TOKEN must be changed in prod mode.")
        if not settings.webhook_secret or settings.webhook_secret == DEFAULT_WEBHOOK_SECRET:
            raise ValueError("WEBHOOK_SECRET must be changed in prod mode.")
