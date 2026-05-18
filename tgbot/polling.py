"""Run the bot with Telegram long polling for local development.

Edit this file when development startup or shutdown behavior changes.
Do not copy this file. Production webhook behavior lives in web.py.
"""

from __future__ import annotations

import logging

from tgbot.bot import create_bot, create_dispatcher
from tgbot.config import Settings, load_settings
from tgbot.db.connection import SQLiteDatabase


logger = logging.getLogger(__name__)


async def run_polling(settings: Settings | None = None) -> None:
    resolved_settings = settings or load_settings()
    db = SQLiteDatabase.connect(resolved_settings.db_path)
    bot = create_bot(resolved_settings)
    dispatcher = create_dispatcher(db)

    try:
        logger.info("Starting bot in polling mode. Database: %s", resolved_settings.db_path)
        await bot.delete_webhook(drop_pending_updates=False)
        await dispatcher.start_polling(bot, db=db)
    finally:
        await dispatcher.storage.close()
        await bot.session.close()
        db.close()
