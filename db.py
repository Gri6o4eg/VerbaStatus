import sqlite3
from contextlib import closing

DB_PATH = "verba.db"


def _get_conn():
    return sqlite3.connect(DB_PATH)


def init_db():
    with closing(_get_conn()) as conn:
        cur = conn.cursor()

        # Статистика сообщений
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_stats (
                chat_id     INTEGER NOT NULL,
                user_id     INTEGER NOT NULL,
                username    TEXT,
                messages    INTEGER NOT NULL DEFAULT 0,
                last_status TEXT,
                PRIMARY KEY (chat_id, user_id)
            )
            """
        )

        # Таблица рангов (конфиг)
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS ranks (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                min_messages INTEGER NOT NULL,
                name         TEXT NOT NULL
            )
            """
        )

        # Если ранги ещё не заданы — заполним дефолтами
        cur.execute("SELECT COUNT(*) FROM ranks")
        count = cur.fetchone()[0]
        if count == 0:
            cur.executemany(
                "INSERT INTO ranks (min_messages, name) VALUES (?, ?)",
                [
                    (0, "Новичок"),
                    (10, "Участник"),
                    (50, "Постоялец"),
                    (200, "Ветеран"),
                    (500, "Легенда"),
                ],
            )

        conn.commit()


def increment_user_message(chat_id: int, user_id: int, username: str | None) -> tuple[int, str | None]:
    """
    Увеличивает счётчик сообщений пользователя и возвращает (messages, last_status).
    """
    with closing(_get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO user_stats(chat_id, user_id, username, messages, last_status)
            VALUES (?, ?, ?, 1, NULL)
            ON CONFLICT(chat_id, user_id)
            DO UPDATE SET
                messages = messages + 1,
                username = COALESCE(?, username)
            """,
            (chat_id, user_id, username, username),
        )
        conn.commit()

        cur.execute(
            "SELECT messages, last_status FROM user_stats WHERE chat_id = ? AND user_id = ?",
            (chat_id, user_id),
        )
        row = cur.fetchone()
        return (row[0], row[1]) if row else (0, None)


def update_user_status(chat_id: int, user_id: int, new_status: str):
    with closing(_get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE user_stats
            SET last_status = ?
            WHERE chat_id = ? AND user_id = ?
            """,
            (new_status, chat_id, user_id),
        )
        conn.commit()


def get_user_stats(chat_id: int, user_id: int):
    with closing(_get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT username, messages, last_status
            FROM user_stats
            WHERE chat_id = ? AND user_id = ?
            """,
            (chat_id, user_id),
        )
        return cur.fetchone()


def get_current_ranks():
    """
    Возвращает список рангов [(min_messages, name), ...] по возрастанию порога.
    """
    with closing(_get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT min_messages, name
            FROM ranks
            ORDER BY min_messages ASC
            """
        )
        return cur.fetchall()


def get_status_by_messages(count: int) -> str:
    """
    Определяет статус по количеству сообщений, исходя из таблицы ranks.
    """
    ranks = get_current_ranks()
    current_name = "Без ранга"

    for min_messages, name in ranks:
        if count >= min_messages:
            current_name = name
        else:
            break

    return current_name


def get_top_users(chat_id: int, limit: int = 10):
    """
    Возвращает TOP N пользователей чата по количеству сообщений:
    [(username_or_empty, messages), ...]
    """
    with closing(_get_conn()) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT COALESCE(username, ''), messages
            FROM user_stats
            WHERE chat_id = ?
            ORDER BY messages DESC
            LIMIT ?
            """,
            (chat_id, limit),
        )
        return cur.fetchall()
