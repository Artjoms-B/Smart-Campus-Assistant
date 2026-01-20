from __future__ import annotations

import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

DEFAULT_DB_PATH = "./data/app.db"
DB_PATH = os.getenv("DATABASE_PATH", DEFAULT_DB_PATH)


def _ensure_parent_dir(db_path: str) -> None:
    Path(db_path).expanduser().resolve().parent.mkdir(parents=True, exist_ok=True)


def get_conn() -> sqlite3.Connection:
    _ensure_parent_dir(DB_PATH)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def conn_ctx():
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def now_iso() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def init_db() -> None:
    """Create tables if they don't exist + FTS5 index for FAQ semantic-ish matching."""
    with conn_ctx() as conn:
        cur = conn.cursor()

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                tags TEXT DEFAULT '',
                created_at TEXT NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS tickets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user TEXT DEFAULT 'anonymous',
                message TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'open',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )

        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user TEXT DEFAULT 'anonymous',
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        conn.execute(
            """
            CREATE VIRTUAL TABLE IF NOT EXISTS faqs_fts USING fts5(
                question,
                answer,
                tags,
                content='faqs',
                content_rowid='id'
            );
            """
        )

        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS faqs_ai AFTER INSERT ON faqs BEGIN
              INSERT INTO faqs_fts(rowid, question, answer, tags)
              VALUES (new.id, new.question, new.answer, COALESCE(new.tags,''));
            END;
            """
        )

        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS faqs_ad AFTER DELETE ON faqs BEGIN
              INSERT INTO faqs_fts(faqs_fts, rowid, question, answer, tags)
              VALUES('delete', old.id, old.question, old.answer, COALESCE(old.tags,''));
            END;
            """
        )

        conn.execute(
            """
            CREATE TRIGGER IF NOT EXISTS faqs_au AFTER UPDATE ON faqs BEGIN
              INSERT INTO faqs_fts(faqs_fts, rowid, question, answer, tags)
              VALUES('delete', old.id, old.question, old.answer, COALESCE(old.tags,''));
              INSERT INTO faqs_fts(rowid, question, answer, tags)
              VALUES (new.id, new.question, new.answer, COALESCE(new.tags,''));
            END;
            """
        )

        row = conn.execute("SELECT COUNT(*) AS c FROM faqs_fts").fetchone()
        if row and int(row["c"]) == 0:
            conn.execute(
                """
                INSERT INTO faqs_fts(rowid, question, answer, tags)
                SELECT id, question, answer, COALESCE(tags,'') FROM faqs;
                """
            )


