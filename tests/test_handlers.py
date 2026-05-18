"""Test Telegram handlers with small fake message objects.

Edit this file when command behavior changes.
Copy the fake-message pattern here when adding another direct handler test.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from tgbot.db.notes import create_note, list_notes
from tgbot.handlers.common import help_command, start_command
from tgbot.handlers.notes import (
    NoteStates,
    USER_REQUIRED_TEXT,
    cancel_command,
    delete_note_command,
    list_notes_command,
    note_command,
    save_note_text,
)


class FakeMessage:
    def __init__(self, text: str = "", *, user_id: int | None = 100) -> None:
        self.text = text
        self.from_user = None if user_id is None else SimpleNamespace(id=user_id)
        self.answers: list[str] = []
        self.answer_kwargs: list[dict] = []

    async def answer(self, text: str, **_kwargs) -> None:
        self.answers.append(text)
        self.answer_kwargs.append(_kwargs)


class FakeState:
    def __init__(self) -> None:
        self.state = None
        self.cleared = False

    async def set_state(self, state) -> None:
        self.state = state

    async def clear(self) -> None:
        self.state = None
        self.cleared = True


@pytest.mark.parametrize("handler", [start_command, help_command])
async def test_common_commands_show_help(handler):
    message = FakeMessage("/start")

    await handler(message)

    assert "Commands:" in message.answers[-1]
    assert "/note" in message.answers[-1]
    assert "/delete <id>" in message.answers[-1]
    assert "parse_mode" not in message.answer_kwargs[-1]


async def test_note_command_starts_fsm_state():
    message = FakeMessage("/note")
    state = FakeState()

    await note_command(message, state)

    assert state.state == NoteStates.waiting_for_text
    assert "Send the note text" in message.answers[-1]


async def test_note_command_requires_telegram_user():
    message = FakeMessage("/note", user_id=None)
    state = FakeState()

    await note_command(message, state)

    assert state.state is None
    assert message.answers[-1] == USER_REQUIRED_TEXT


async def test_save_note_text_creates_note_and_clears_state(db):
    message = FakeMessage("Remember this")
    state = FakeState()

    await save_note_text(message, state, db)

    notes = list_notes(db, 100)
    assert len(notes) == 1
    assert notes[0]["text"] == "Remember this"
    assert state.cleared is True
    assert "Saved note" in message.answers[-1]


async def test_save_note_text_requires_telegram_user(db):
    message = FakeMessage("Remember this", user_id=None)
    state = FakeState()

    await save_note_text(message, state, db)

    assert list_notes(db, 100) == []
    assert state.cleared is False
    assert message.answers[-1] == USER_REQUIRED_TEXT


async def test_save_note_text_rejects_commands(db):
    message = FakeMessage("/start")
    state = FakeState()

    await save_note_text(message, state, db)

    assert list_notes(db, 100) == []
    assert state.cleared is False
    assert "plain text" in message.answers[-1]


async def test_list_notes_command_handles_empty_list(db):
    message = FakeMessage("/notes")

    await list_notes_command(message, db)

    assert "do not have notes" in message.answers[-1]


async def test_list_notes_command_requires_telegram_user(db):
    message = FakeMessage("/notes", user_id=None)

    await list_notes_command(message, db)

    assert message.answers[-1] == USER_REQUIRED_TEXT


async def test_list_notes_command_shows_saved_notes(db):
    create_note(db, 100, "Alpha")
    create_note(db, 100, "Beta")
    message = FakeMessage("/notes")

    await list_notes_command(message, db)

    assert "Your notes:" in message.answers[-1]
    assert "Alpha" in message.answers[-1]
    assert "Beta" in message.answers[-1]


async def test_list_notes_command_shows_limit_header(db):
    for index in range(10):
        create_note(db, 100, f"Note {index}")
    message = FakeMessage("/notes")

    await list_notes_command(message, db)

    assert message.answers[-1].startswith("Your last 10 notes:")


async def test_delete_note_command_validates_id(db):
    message = FakeMessage("/delete")

    await delete_note_command(message, SimpleNamespace(args=None), db)

    assert "Use /delete <id>" in message.answers[-1]


@pytest.mark.parametrize("raw_args", ["²", "abc", "0"])
async def test_delete_note_command_rejects_bad_ids(raw_args, db):
    message = FakeMessage(f"/delete {raw_args}")

    await delete_note_command(message, SimpleNamespace(args=raw_args), db)

    assert "Use /delete <id>" in message.answers[-1]


async def test_delete_note_command_requires_telegram_user(db):
    message = FakeMessage("/delete 1", user_id=None)

    await delete_note_command(message, SimpleNamespace(args="1"), db)

    assert message.answers[-1] == USER_REQUIRED_TEXT


async def test_delete_note_command_deletes_owned_note(db):
    note = create_note(db, 100, "Remove me")
    message = FakeMessage(f"/delete {note['id']}")

    await delete_note_command(message, SimpleNamespace(args=str(note["id"])), db)

    assert list_notes(db, 100) == []
    assert "Deleted note" in message.answers[-1]


async def test_delete_note_command_reports_missing_note(db):
    message = FakeMessage("/delete 999")

    await delete_note_command(message, SimpleNamespace(args="999"), db)

    assert "was not found" in message.answers[-1]


async def test_cancel_command_clears_state():
    message = FakeMessage("/cancel")
    state = FakeState()
    state.state = NoteStates.waiting_for_text

    await cancel_command(message, state)

    assert state.cleared is True
    assert message.answers[-1] == "Cancelled."
