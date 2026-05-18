"""Handle the demo private notes commands.

Edit this file when note command behavior changes.
Copy this file as a starting point for another small handler feature.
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


router = Router(name="notes")


class NoteStates(StatesGroup):
    waiting_for_text = State()


@router.message(Command("note"))
async def note_command(message: Message, state: FSMContext) -> None:
    await state.set_state(NoteStates.waiting_for_text)
    await message.answer("Send the note text. Use /cancel to stop.")


@router.message(Command("cancel"))
async def cancel_command(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Cancelled.")


@router.message(NoteStates.waiting_for_text)
async def save_note_text(message: Message, state: FSMContext, db: SQLiteDatabase) -> None:
    user_id = _require_user_id(message)
    text = (message.text or "").strip()
    if not text or text.startswith("/"):
        await message.answer("Please send plain text for the note, or use /cancel.")
        return

    note = create_note(db, user_id, text)
    await state.clear()
    await message.answer(f"Saved note #{note['id']}.")


@router.message(Command("notes"))
async def list_notes_command(message: Message, db: SQLiteDatabase) -> None:
    user_id = _require_user_id(message)
    notes = list_notes(db, user_id)
    if not notes:
        await message.answer("You do not have notes yet. Use /note to add one.")
        return

    lines = ["Your notes:"]
    for note in notes:
        lines.append(f"#{note['id']}: {note['text']}")
    await message.answer("\n".join(lines))


@router.message(Command("delete"))
async def delete_note_command(message: Message, command: CommandObject, db: SQLiteDatabase) -> None:
    user_id = _require_user_id(message)
    note_id = _parse_note_id(command.args)
    if note_id is None:
        await message.answer("Use /delete <id>, for example /delete 3.")
        return

    if delete_note(db, user_id, note_id):
        await message.answer(f"Deleted note #{note_id}.")
        return
    await message.answer(f"Note #{note_id} was not found.")


def _parse_note_id(raw_args: str | None) -> int | None:
    if raw_args is None:
        return None
    raw_value = raw_args.strip()
    if not raw_value.isdigit():
        return None
    note_id = int(raw_value)
    return note_id if note_id > 0 else None


def _require_user_id(message: Message) -> int:
    if message.from_user is None:
        raise ValueError("This command requires a Telegram user.")
    return int(message.from_user.id)
