"""Shared pytest fixtures for the Telegram bot template.

Edit this file when tests need another common fixture.
Copy a fixture pattern here when adding another small shared test resource.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from tgbot.db.connection import SQLiteDatabase


@pytest.fixture
def db() -> Iterator[SQLiteDatabase]:
    database = SQLiteDatabase.connect(":memory:")
    try:
        yield database
    finally:
        database.close()
