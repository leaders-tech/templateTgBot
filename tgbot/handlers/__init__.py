"""Wire Telegram handler routers into the dispatcher.

Edit this file when adding or removing top-level routers.
Copy the include pattern when adding another handler module.
"""

from __future__ import annotations

from aiogram import Dispatcher

from tgbot.handlers import common, notes


def include_routers(dispatcher: Dispatcher) -> None:
    dispatcher.include_router(common.create_router())
    dispatcher.include_router(notes.create_router())
