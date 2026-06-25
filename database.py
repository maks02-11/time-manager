import sqlite3
from datetime import date
from contextlib import contextmanager

DB_PATH = "coach.db"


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
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                estimated_minutes INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'not_started',
                plan_date TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS day_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                plan_date TEXT NOT NULL,
                UNIQUE(user_id, plan_date)
            );

            CREATE TABLE IF NOT EXISTS user_state (
                user_id INTEGER PRIMARY KEY,
                state TEXT,
                last_checkin TIMESTAMP,
                planning_step TEXT
            );
        """)


# --- Tasks ---

def add_task(user_id: int, title: str, estimated_minutes: int, plan_date: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO tasks (user_id, title, estimated_minutes, plan_date) VALUES (?,?,?,?)",
            (user_id, title, estimated_minutes, plan_date)
        )
        return cur.lastrowid


def get_tasks(user_id: int, plan_date: str) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM tasks WHERE user_id=? AND plan_date=? ORDER BY id",
            (user_id, plan_date)
        ).fetchall()
    return [dict(r) for r in rows]


def update_task_status(task_id: int, status: str):
    with get_conn() as conn:
        conn.execute("UPDATE tasks SET status=? WHERE id=?", (status, task_id))


def delete_task(task_id: int, user_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM tasks WHERE id=? AND user_id=?", (task_id, user_id))


def clear_tasks(user_id: int, plan_date: str):
    with get_conn() as conn:
        conn.execute("DELETE FROM tasks WHERE user_id=? AND plan_date=?", (user_id, plan_date))


# --- User state ---

def get_state(user_id: int) -> dict:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM user_state WHERE user_id=?", (user_id,)).fetchone()
    return dict(row) if row else {}


def set_state(user_id: int, state: str, planning_step: str = None):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO user_state (user_id, state, planning_step)
            VALUES (?,?,?)
            ON CONFLICT(user_id) DO UPDATE SET state=excluded.state, planning_step=excluded.planning_step
        """, (user_id, state, planning_step))


def clear_state(user_id: int):
    with get_conn() as conn:
        conn.execute("UPDATE user_state SET state=NULL, planning_step=NULL WHERE user_id=?", (user_id,))


def update_last_checkin(user_id: int):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO user_state (user_id, last_checkin)
            VALUES (?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET last_checkin=CURRENT_TIMESTAMP
        """, (user_id,))


def get_all_user_ids() -> list[int]:
    with get_conn() as conn:
        rows = conn.execute("SELECT DISTINCT user_id FROM user_state").fetchall()
    return [r["user_id"] for r in rows]


def get_silent_users(threshold_minutes: int) -> list[int]:
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT user_id FROM user_state
            WHERE last_checkin IS NOT NULL
            AND state IS NULL
            AND (CAST(strftime('%s','now') AS INTEGER) - CAST(strftime('%s', last_checkin) AS INTEGER)) > ?
        """, (threshold_minutes * 60,)).fetchall()
    return [r["user_id"] for r in rows]
