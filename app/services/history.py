import json
from typing import Any

from app.database import get_connection


def _serialize(row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "court_id": row["court_id"],
        "category_id": row["category_id"],
        "title": row["title"],
        "start": row["start"],
        "end": row["end"],
        "series_id": row["series_id"],
        "recurrence_rule": row["recurrence_rule"],
        "recurrence_end": row["recurrence_end"],
    }


def _booking_row(conn, booking_id: int):
    return conn.execute(
        """
        SELECT id, court_id, category_id, title, start, end,
               series_id, recurrence_rule, recurrence_end
        FROM bookings WHERE id = ?
        """,
        (booking_id,),
    ).fetchone()


def log_action(
    conn,
    action: str,
    *,
    booking_id: int | None = None,
    series_id: str | None = None,
    old_data: Any = None,
    new_data: Any = None,
) -> None:
    conn.execute(
        """
        INSERT INTO booking_history
            (booking_id, series_id, action, old_data, new_data)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            booking_id,
            series_id,
            action,
            json.dumps(old_data, ensure_ascii=False) if old_data is not None else None,
            json.dumps(new_data, ensure_ascii=False) if new_data is not None else None,
        ),
    )


def can_undo() -> bool:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id FROM booking_history
            WHERE undone = 0
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
    return row is not None


def undo_last() -> dict | None:
    with get_connection() as conn:
        entry = conn.execute(
            """
            SELECT id, booking_id, series_id, action, old_data, new_data
            FROM booking_history
            WHERE undone = 0
            ORDER BY id DESC
            LIMIT 1
            """
        ).fetchone()
        if entry is None:
            return None

        action = entry["action"]
        old_data = json.loads(entry["old_data"]) if entry["old_data"] else None
        new_data = json.loads(entry["new_data"]) if entry["new_data"] else None

        if action == "created":
            _undo_create(conn, new_data)
        elif action == "updated":
            _undo_update(conn, old_data)
        elif action == "deleted":
            _undo_delete(conn, old_data)
        else:
            return None

        conn.execute(
            "UPDATE booking_history SET undone = 1 WHERE id = ?",
            (entry["id"],),
        )

    return {"action": action, "undone": True}


def _undo_create(conn, new_data: Any) -> None:
    if isinstance(new_data, dict) and "booking_ids" in new_data:
        for booking_id in new_data["booking_ids"]:
            conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        return
    if isinstance(new_data, dict) and "id" in new_data:
        conn.execute("DELETE FROM bookings WHERE id = ?", (new_data["id"],))


def _undo_update(conn, old_data: Any) -> None:
    if isinstance(old_data, list):
        for item in old_data:
            _restore_booking(conn, item)
        return
    if isinstance(old_data, dict):
        _restore_booking(conn, old_data)


def _undo_delete(conn, old_data: Any) -> None:
    if isinstance(old_data, list):
        for item in old_data:
            _restore_booking(conn, item)
        return
    if isinstance(old_data, dict):
        _restore_booking(conn, old_data)


def _restore_booking(conn, data: dict) -> None:
    conn.execute(
        """
        INSERT OR REPLACE INTO bookings
            (id, court_id, category_id, title, start, end,
             recurrence_rule, recurrence_end, series_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            data["id"],
            data["court_id"],
            data["category_id"],
            data["title"],
            data["start"],
            data["end"],
            data.get("recurrence_rule"),
            data.get("recurrence_end"),
            data.get("series_id"),
        ),
    )
