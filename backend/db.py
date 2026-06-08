"""
SQLite persistence layer — scoped per user.

Every model call is logged with the user_id of the signed-in user, and every
read filters by that user_id. One person can never see another person's rows.
"""
import sqlite3
import os
from contextlib import contextmanager
from datetime import datetime, timezone

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "usage.db"))


@contextmanager
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS requests (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       TEXT    NOT NULL,
                ts            TEXT    NOT NULL,
                session_id    TEXT    NOT NULL,
                model         TEXT    NOT NULL,
                input_tokens  INTEGER NOT NULL,
                output_tokens INTEGER NOT NULL,
                total_tokens  INTEGER NOT NULL,
                credits       REAL    NOT NULL,
                latency_ms    INTEGER,
                status        TEXT    NOT NULL DEFAULT 'ok'
            )
            """
        )
        # Composite indexes so per-user filtering stays fast.
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_session ON requests(user_id, session_id)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_model ON requests(user_id, model)")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_user_ts ON requests(user_id, ts)")


def log_request(user_id, session_id, model, input_tokens, output_tokens, credits,
                latency_ms=None, status="ok"):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO requests
               (user_id, ts, session_id, model, input_tokens, output_tokens,
                total_tokens, credits, latency_ms, status)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (
                user_id,
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
                session_id, model, input_tokens, output_tokens,
                (input_tokens or 0) + (output_tokens or 0),
                credits, latency_ms, status,
            ),
        )


def summary(user_id):
    with get_conn() as conn:
        row = conn.execute(
            """SELECT
                 COUNT(*)                      AS requests,
                 COUNT(DISTINCT session_id)    AS sessions,
                 COUNT(DISTINCT model)         AS models,
                 COALESCE(SUM(total_tokens),0) AS tokens,
                 COALESCE(SUM(input_tokens),0) AS input_tokens,
                 COALESCE(SUM(output_tokens),0) AS output_tokens,
                 COALESCE(SUM(credits),0)      AS credits
               FROM requests WHERE user_id = ?""",
            (user_id,),
        ).fetchone()
        return dict(row)


def by_model(user_id):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT model,
                      COUNT(*)                      AS requests,
                      COALESCE(SUM(total_tokens),0) AS tokens,
                      COALESCE(SUM(credits),0)      AS credits
               FROM requests WHERE user_id = ?
               GROUP BY model ORDER BY credits DESC""",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def by_session(user_id):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT session_id,
                      COUNT(*)                      AS requests,
                      COALESCE(SUM(total_tokens),0) AS tokens,
                      COALESCE(SUM(credits),0)      AS credits,
                      MIN(ts)                       AS started,
                      MAX(ts)                       AS last_active
               FROM requests WHERE user_id = ?
               GROUP BY session_id ORDER BY last_active DESC""",
            (user_id,),
        ).fetchall()
        return [dict(r) for r in rows]


def daily_usage(user_id, days=14):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT substr(ts,1,10) AS day,
                      COALESCE(SUM(total_tokens),0) AS tokens,
                      COALESCE(SUM(credits),0)      AS credits,
                      COUNT(*)                      AS requests
               FROM requests WHERE user_id = ?
               GROUP BY day ORDER BY day DESC LIMIT ?""",
            (user_id, days),
        ).fetchall()
        return list(reversed([dict(r) for r in rows]))


def recent(user_id, limit=25):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM requests WHERE user_id = ? ORDER BY id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
        return [dict(r) for r in rows]
