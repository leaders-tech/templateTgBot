"""Test full dispatcher routing for the demo Telegram note flow.

Edit this file when router wiring or FSM behavior changes.
Copy this pattern when a handler bug needs real aiogram routing coverage.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import SendMessage
from aiogram.methods.base import TelegramMethod
from aiogram.types import Chat, Message, Update, User

from tgbot.bot import create_dispatcher
from tgbot.db.notes import list_notes


class RecordingSession(BaseSession):
    """Capture outgoing Telegram methods without contacting Telegram."""

    def __init__(self) -> None:
        super().__init__()
        self.sent_messages: list[SendMessage] = []

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[Any],
        timeout: int | None = None,
    ) -> Any:
        if isinstance(method, SendMessage):
            self.sent_messages.append(method)
            return Message(
                message_id=10_000 + len(self.sent_messages),
                date=datetime.now(UTC),
                chat=Chat(id=int(method.chat_id), type="private"),
                text=method.text,
            )
        return True

    async def stream_content(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
        timeout: int = 30,
        chunk_size: int = 65_536,
        raise_for_status: bool = True,
    ) -> AsyncGenerator[bytes, None]:
        if False:
            yield b""

    async def close(self) -> None:
        return None


def make_update(text: str, update_id: int) -> Update:
    return Update(
        update_id=update_id,
        message=Message(
            message_id=update_id,
            date=datetime.now(UTC),
            chat=Chat(id=100, type="private"),
            from_user=User(id=100, is_bot=False, first_name="Student"),
            text=text,
        ),
    )


async def test_dispatcher_note_flow_saves_text_after_note_command(db):
    dispatcher = create_dispatcher(db)
    session = RecordingSession()
    bot = Bot(token="123456:test-token", session=session)

    try:
        await dispatcher.feed_update(bot, make_update("/note", 1), db=db)
        await dispatcher.feed_update(bot, make_update("O-lo-lo!", 2), db=db)
        await dispatcher.feed_update(bot, make_update("/notes", 3), db=db)
    finally:
        await dispatcher.storage.close()
        await bot.session.close()

    notes = list_notes(db, 100)
    answer_texts = [message.text for message in session.sent_messages]

    assert len(notes) == 1
    assert notes[0]["text"] == "O-lo-lo!"
    assert "Send the note text. Use /cancel to stop." in answer_texts
    assert "Saved note #1." in answer_texts
    assert any("O-lo-lo!" in text for text in answer_texts)
