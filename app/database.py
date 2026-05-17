import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.config import BOOKING_CATEGORIES, COURT_COUNT, DATABASE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS courts (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS categories (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    color TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    court_id INTEGER NOT NULL REFERENCES courts(id),
    category_id INTEGER NOT NULL REFERENCES categories(id),
    title TEXT NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    recurrence_rule TEXT,
    recurrence_end TEXT,
    series_id TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS booking_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER,
    series_id TEXT,
    action TEXT NOT NULL,
    old_data TEXT,
    new_data TEXT,
    undone INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

SAMPLE_BOOKINGS = [
    (1, 1, "Training – Müller", 9, 0),
    (3, 2, "Punktspiel – Team A", 10, 0),
    (5, 3, "Vereinsmitglied – Schmidt", 11, 30),
    (2, 4, "Gastspieler – Weber", 14, 0),
    (7, 1, "Training – Jugend", 16, 0),
    (9, 2, "Punktspiel – Team B", 18, 0),
]


def init_db() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.executescript(SCHEMA)
        _migrate(conn)
        _sync_categories(conn)
        _seed_if_empty(conn)


def _migrate(conn: sqlite3.Connection) -> None:
    booking_cols = {row[1] for row in conn.execute("PRAGMA table_info(bookings)").fetchall()}
    if "series_id" not in booking_cols:
        conn.execute("ALTER TABLE bookings ADD COLUMN series_id TEXT")


def _sync_categories(conn: sqlite3.Connection) -> None:
    for cat in BOOKING_CATEGORIES:
        conn.execute(
            """
            INSERT INTO categories (id, name, color) VALUES (?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                name = excluded.name,
                color = excluded.color
            """,
            (cat["id"], cat["name"], cat["color"]),
        )


def _seed_if_empty(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) FROM courts").fetchone()[0]
    if count > 0:
        return

    for i in range(1, COURT_COUNT + 1):
        conn.execute(
            "INSERT INTO courts (id, name, active) VALUES (?, ?, 1)",
            (i, f"Platz {i}"),
        )

    from datetime import date, datetime, time, timedelta

    from app.config import SLOT_MINUTES

    today = date.today()
    slot = timedelta(minutes=SLOT_MINUTES)
    for court_id, category_id, title, hour, minute in SAMPLE_BOOKINGS:
        start = datetime.combine(today, time(hour, minute))
        end = start + slot
        conn.execute(
            """
            INSERT INTO bookings (court_id, category_id, title, start, end)
            VALUES (?, ?, ?, ?, ?)
            """,
            (court_id, category_id, title, start.isoformat(), end.isoformat()),
        )

    conn.commit()


@contextmanager
def get_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
