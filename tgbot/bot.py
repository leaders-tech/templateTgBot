"""Create aiogram Bot and Dispatcher instances.

Edit this file when global bot defaults, storage, or router wiring changes.
Copy the dispatcher pattern only when adding another entrypoint.
"""

from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from tgbot.config import Settings
from tgbot.db.connection import SQLiteDatabase
from tgbot.handlers import include_routers
from tgbot.storage import SQLiteStorage


def create_bot(settings: Settings) -> Bot:
    return Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(db: SQLiteDatabase) -> Dispatcher:
    dispatcher = Dispatcher(storage=SQLiteStorage(db))
    include_routers(dispatcher)
    return dispatcher
