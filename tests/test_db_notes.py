"""Test SQLite schema and note helpers.

Edit this file when note persistence behavior changes.
Copy a test pattern here when adding another table-backed feature.
"""

from tgbot.db.notes import create_note, delete_note, list_notes


def test_schema_creates_expected_tables(db):
    rows = db.conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    table_names = {row["name"] for row in rows}

    assert "bot_fsm" in table_names
    assert "notes" in table_names


def test_create_and_list_notes(db):
    first = create_note(db, 100, "First note")
    second = create_note(db, 100, "Second note")
    create_note(db, 200, "Other user note")

    notes = list_notes(db, 100)

    assert [note["id"] for note in notes] == [second["id"], first["id"]]
    assert [note["text"] for note in notes] == ["Second note", "First note"]


def test_delete_note_is_user_scoped(db):
    own_note = create_note(db, 100, "Private")
    other_note = create_note(db, 200, "Other")

    assert delete_note(db, 100, other_note["id"]) is False
    assert delete_note(db, 100, own_note["id"]) is True
    assert list_notes(db, 100) == []
    assert len(list_notes(db, 200)) == 1


def test_delete_missing_note_returns_false(db):
    assert delete_note(db, 100, 999) is False
