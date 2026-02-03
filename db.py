import sqlite3
from contextlib import closing

DB_PATH = "verba.db"


def init_db():
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_stats (
                chat_id     INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                username    TEXT,
                messages    INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (chat_id, user_id)
            )
            """
        )
        conn.commit()


def increment_user_message(chat_id: int, user_id: int, username: str | None) -> int:
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO user_stats(chat_id, user_id, username, messages)
            VALUES (?, ?, ?, 1)
            ON CONFLICT(chat_id, user_id)
            DO UPDATE SET
                messages = messages + 1,
                username = COALESCE(?, username)
            """,
            (chat_id, user_id, username, username),
        )
        conn.commit()

        cur.execute(
            "SELECT messages FROM user_stats WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id),
        )
        row = cur.fetchone()
        return row[0] if row else 0


def get_user_stats(chat_id: int, user_id: int):
    with closing(sqlite3.connect(DB_PATH)) as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT username, messages FROM user_stats WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id),
        )
        return cur.fetchone()


def get_status_by_messages(count: int) -> str:
    if count < 10:
        return "Новичок"
    if count < 50:
        return "Участник"
    if count < 200:
        return "Постоялец"
    return "Ветеран"
