"""Handle common public commands such as /start and /help.

Edit this file when starter command text changes.
Copy this router pattern when adding another simple command group.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.types import Message


router = Router(name="common")

HELP_TEXT = (
    "Hi! This is a small aiogram + SQLite template bot.\n\n"
    "Commands:\n"
    "/note - save a private note\n"
    "/notes - list your notes\n"
    "/delete <id> - delete a note\n"
    "/cancel - cancel the current action"
)


@router.message(CommandStart())
async def start_command(message: Message) -> None:
    await message.answer(HELP_TEXT)


@router.message(Command("help"))
async def help_command(message: Message) -> None:
    await message.answer(HELP_TEXT)
