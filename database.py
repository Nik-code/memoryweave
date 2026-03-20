"""SQLite access: init schema, import rows, read for embedding."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable, List, Sequence, Tuple

from config import DATA_DIR, DB_PATH


def connect() -> sqlite3.Connection:
    """Open SQLite with row factory and foreign keys."""
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Create tables from schema.sql if missing."""
    schema_path = Path(__file__).resolve().parent / "schema.sql"
    sql = schema_path.read_text(encoding="utf-8")
    with connect() as conn:
        conn.executescript(sql)


def reset_db() -> None:
    """Remove the current SQLite archive and recreate an empty schema."""
    if DB_PATH.exists():
        DB_PATH.unlink()
    init_db()


def create_chat(name: str, source_file: str | None) -> int:
    """
    Insert a chat row.

    Args:
        name: Human-readable label (e.g. export filename stem).
        source_file: Original path string for traceability.

    Returns:
        New chat id.
    """
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO chats (name, source_file) VALUES (?, ?)",
            (name, source_file),
        )
        conn.commit()
        return int(cur.lastrowid)


def insert_messages(
    chat_id: int,
    rows: Sequence[Tuple[str, str, str, str]],
) -> int:
    """
    Bulk-insert messages for one chat.

    Args:
        chat_id: Parent chat id.
        rows: Tuples of (ts_iso, sender, body, msg_type).

    Returns:
        Number of rows inserted.
    """
    if not rows:
        return 0
    with connect() as conn:
        conn.executemany(
            """
            INSERT INTO messages (chat_id, ts, sender, body, msg_type)
            VALUES (?, ?, ?, ?, ?)
            """,
            [(chat_id, ts, sender, body, mtype) for ts, sender, body, mtype in rows],
        )
        conn.commit()
    return len(rows)


def message_count() -> int:
    """Return total messages across all chats."""
    with connect() as conn:
        row = conn.execute("SELECT COUNT(*) FROM messages").fetchone()
        return int(row[0]) if row else 0


def chat_summaries() -> List[dict[str, Any]]:
    """List chats with message counts."""
    with connect() as conn:
        cur = conn.execute(
            """
            SELECT c.id, c.name, c.imported_at, COUNT(m.id) AS n
            FROM chats c
            LEFT JOIN messages m ON m.chat_id = c.id
            GROUP BY c.id
            ORDER BY c.id
            """
        )
        return [dict(r) for r in cur.fetchall()]


def list_chats() -> List[sqlite3.Row]:
    """Return chats ordered by import id."""
    with connect() as conn:
        cur = conn.execute(
            """
            SELECT id, name, source_file, imported_at
            FROM chats
            ORDER BY id
            """
        )
        return cur.fetchall()


def iter_message_documents() -> Iterable[sqlite3.Row]:
    """
    Yield message rows for embedding (id, chat_id, ts, sender, body, msg_type).
    """
    with connect() as conn:
        cur = conn.execute(
            """
            SELECT id, chat_id, ts, sender, body, msg_type
            FROM messages
            ORDER BY chat_id, ts, id
            """
        )
        for row in cur:
            yield row


def iter_chat_messages(chat_id: int) -> Iterable[sqlite3.Row]:
    """Yield messages for a single chat in chronological order."""
    with connect() as conn:
        cur = conn.execute(
            """
            SELECT id, ts, sender, body, msg_type
            FROM messages
            WHERE chat_id = ?
            ORDER BY ts, id
            """,
            (chat_id,),
        )
        for row in cur:
            yield row
