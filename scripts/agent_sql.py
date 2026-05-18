"""Run one SQL statement against the configured agent SQLite database.

Edit this file when agent database inspection output needs to change.
Copy this file only when adding another tiny agent inspection script.
"""

from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/agent_sql.py 'select ...'")

    db_path = Path(os.environ.get("DB_PATH", ".agent/agent.sqlite3"))
    sql = sys.argv[1]
    if not db_path.exists():
        raise SystemExit(f"Database does not exist: {db_path}")

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        cursor = conn.execute(sql)
        rows = cursor.fetchall()
        if not rows:
            print("No rows.")
            return
        headers = rows[0].keys()
        print("\t".join(headers))
        for row in rows:
            print("\t".join(str(row[header]) for header in headers))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
