"""Handle common public commands such as /start and /help.

Edit this file when starter command text changes.
Copy this create_router pattern when adding another simple command group.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message


HELP_TEXT = (
    "Hi! This is a small aiogram + SQLite template bot.\n\n"
    "Commands:\n"
    "/note - save a private note\n"
    "/notes - list your notes\n"
    "/delete <id> - delete a note\n"
    "/cancel - cancel the current action"
)


async def start_command(message: Message) -> None:
    await message.answer(HELP_TEXT)


async def help_command(message: Message) -> None:
    await message.answer(HELP_TEXT)


def create_router() -> Router:
    router = Router(name="common")
    router.message.register(start_command, CommandStart())
    router.message.register(help_command, Command("help"))
    return router
