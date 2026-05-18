"""Run the aiohttp webhook application used in production.

Edit this file when webhook routing, health checks, or startup behavior changes.
Copy the app factory pattern only when adding another small HTTP entrypoint.
"""

from __future__ import annotations

import logging

from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application

from tgbot.bot import create_bot, create_dispatcher
from tgbot.config import Settings, load_settings
from tgbot.db.connection import SQLiteDatabase


logger = logging.getLogger(__name__)
SETTINGS_KEY = web.AppKey("settings", Settings)
DB_KEY = web.AppKey("db", SQLiteDatabase)
BOT_KEY = web.AppKey("bot", Bot)
DISPATCHER_KEY = web.AppKey("dispatcher", Dispatcher)


async def health(request: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})


async def set_webhook_if_needed(bot: Bot, settings: Settings) -> bool:
    if not settings.is_prod or settings.skip_telegram_webhook_setup:
        return False
    if settings.public_base_url is None:
        logger.warning(
            "PUBLIC_BASE_URL is not set. The web server is running, but Telegram webhook registration was skipped. "
            "Set PUBLIC_BASE_URL to the public tlfpaas project URL and redeploy."
        )
        return False
    await bot.set_webhook(settings.webhook_url)
    return True


async def _on_startup(app: web.Application) -> None:
    await set_webhook_if_needed(app[BOT_KEY], app[SETTINGS_KEY])


async def _close_db(app: web.Application) -> None:
    db = app.get(DB_KEY)
    if db is not None:
        db.close()


def create_web_app(
    settings: Settings | None = None,
    *,
    register_webhook: bool = True,
    db: SQLiteDatabase | None = None,
    bot: Bot | None = None,
    dispatcher: Dispatcher | None = None,
) -> web.Application:
    resolved_settings = settings or load_settings()
    resolved_db = db or SQLiteDatabase.connect(resolved_settings.db_path)

    app = web.Application()
    app[SETTINGS_KEY] = resolved_settings
    app[DB_KEY] = resolved_db
    app.router.add_get("/health", health)

    if register_webhook:
        resolved_bot = bot or create_bot(resolved_settings)
        resolved_dispatcher = dispatcher or create_dispatcher(resolved_db)
        app[BOT_KEY] = resolved_bot
        app[DISPATCHER_KEY] = resolved_dispatcher

        SimpleRequestHandler(
            dispatcher=resolved_dispatcher,
            bot=resolved_bot,
            db=resolved_db,
            # Telegram gets a fast 200 OK while handlers continue in the background.
            handle_in_background=True,
        ).register(app, path=resolved_settings.webhook_path)
        setup_application(app, resolved_dispatcher, bot=resolved_bot, db=resolved_db)
        app.on_startup.append(_on_startup)

    app.on_cleanup.append(_close_db)
    return app


def run_web_app(settings: Settings | None = None) -> None:
    resolved_settings = settings or load_settings()
    web.run_app(
        create_web_app(resolved_settings),
        host=resolved_settings.app_host,
        port=resolved_settings.app_port,
    )


if __name__ == "__main__":
    run_web_app()
