"""Read and write private notes in SQLite.

Edit this file when the demo notes feature changes.
Copy this file as a starting point when adding another small table-backed feature.
"""

from __future__ import annotations

from typing import TypedDict

from tgbot.db.connection import SQLiteDatabase


class Note(TypedDict):
    id: int
    telegram_user_id: int
    text: str
    created_at: str


def create_note(db: SQLiteDatabase, telegram_user_id: int, text: str) -> Note:
    clean_text = text.strip()
    if not clean_text:
        raise ValueError("Note text is required.")

    cursor = db.conn.execute(
        """
        INSERT INTO notes (telegram_user_id, text)
        VALUES (?, ?)
        """,
        (telegram_user_id, clean_text),
    )
    db.conn.commit()
    note_id = int(cursor.lastrowid)
    row = db.conn.execute(
        "SELECT id, telegram_user_id, text, created_at FROM notes WHERE id = ?",
        (note_id,),
    ).fetchone()
    return _row_to_note(row)


def list_notes(db: SQLiteDatabase, telegram_user_id: int, *, limit: int = 10) -> list[Note]:
    rows = db.conn.execute(
        """
        SELECT id, telegram_user_id, text, created_at
        FROM notes
        WHERE telegram_user_id = ?
        ORDER BY id DESC
        LIMIT ?
        """,
        (telegram_user_id, limit),
    ).fetchall()
    return [_row_to_note(row) for row in rows]


def delete_note(db: SQLiteDatabase, telegram_user_id: int, note_id: int) -> bool:
    cursor = db.conn.execute(
        """
        DELETE FROM notes
        WHERE id = ? AND telegram_user_id = ?
        """,
        (note_id, telegram_user_id),
    )
    db.conn.commit()
    return cursor.rowcount > 0


def _row_to_note(row) -> Note:
    return {
        "id": int(row["id"]),
        "telegram_user_id": int(row["telegram_user_id"]),
        "text": str(row["text"]),
        "created_at": str(row["created_at"]),
    }
