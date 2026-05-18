"""Handle the demo private notes commands.

Edit this file when note command behavior changes.
Copy this create_router pattern as a starting point for another small handler feature.
"""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.filters.command import CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message

from tgbot.db.connection import SQLiteDatabase
from tgbot.db.notes import create_note, delete_note, list_notes


USER_REQUIRED_TEXT = "This command works only for Telegram users."


class NoteStates(StatesGroup):
    waiting_for_text = State()


async def note_command(message: Message, state: FSMContext) -> None:
    if await _get_user_id_or_answer(message) is None:
        return
    await state.set_state(NoteStates.waiting_for_text)
    await message.answer("Send the note text. Use /cancel to stop.")


async def cancel_command(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Cancelled.")


async def save_note_text(message: Message, state: FSMContext, db: SQLiteDatabase) -> None:
    user_id = await _get_user_id_or_answer(message)
    if user_id is None:
        return
    text = (message.text or "").strip()
    if not text or text.startswith("/"):
        await message.answer("Please send plain text for the note, or use /cancel.")
        return

    note = create_note(db, user_id, text)
    await state.clear()
    await message.answer(f"Saved note #{note['id']}.")


async def list_notes_command(message: Message, db: SQLiteDatabase) -> None:
    user_id = await _get_user_id_or_answer(message)
    if user_id is None:
        return
    notes = list_notes(db, user_id)
    if not notes:
        await message.answer("You do not have notes yet. Use /note to add one.")
        return

    lines = ["Your last 10 notes:" if len(notes) == 10 else "Your notes:"]
    for note in notes:
        lines.append(f"#{note['id']}: {note['text']}")
    await message.answer("\n".join(lines))


async def delete_note_command(message: Message, command: CommandObject, db: SQLiteDatabase) -> None:
    user_id = await _get_user_id_or_answer(message)
    if user_id is None:
        return
    note_id = _parse_note_id(command.args)
    if note_id is None:
        await message.answer("Use /delete <id>, for example /delete 3.")
        return

    if delete_note(db, user_id, note_id):
        await message.answer(f"Deleted note #{note_id}.")
        return
    await message.answer(f"Note #{note_id} was not found.")


def create_router() -> Router:
    router = Router(name="notes")
    router.message.register(note_command, Command("note"))
    router.message.register(cancel_command, Command("cancel"))
    router.message.register(save_note_text, NoteStates.waiting_for_text)
    router.message.register(list_notes_command, Command("notes"))
    router.message.register(delete_note_command, Command("delete"))
    return router


def _parse_note_id(raw_args: str | None) -> int | None:
    if raw_args is None:
        return None
    try:
        note_id = int(raw_args.strip())
    except ValueError:
        return None
    return note_id if note_id > 0 else None


async def _get_user_id_or_answer(message: Message) -> int | None:
    if message.from_user is None:
        await message.answer(USER_REQUIRED_TEXT)
        return None
    return int(message.from_user.id)
