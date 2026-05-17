import uuid
from datetime import datetime, timedelta

from app.database import get_connection
from app.schemas import BookingCreate, BookingUpdate
from app.services import history as history_service


class BookingConflictError(Exception):
    pass


def _parse_dt(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is not None:
        dt = dt.astimezone().replace(tzinfo=None)
    return dt


def _format_time_range(start: datetime, end: datetime) -> str:
    return f"{start.strftime('%H:%M')}–{end.strftime('%H:%M')} Uhr"


def _row_to_event(row) -> dict:
    props = {
        "categoryId": row["category_id"],
        "categoryName": row["category_name"],
    }
    if row["series_id"]:
        props["seriesId"] = row["series_id"]
    if row["recurrence_rule"]:
        props["recurring"] = True
    return {
        "id": str(row["id"]),
        "resourceId": str(row["court_id"]),
        "title": row["title"],
        "start": row["start"],
        "end": row["end"],
        "backgroundColor": row["color"],
        "borderColor": row["color"],
        "extendedProps": props,
    }


def _serialize_row(row) -> dict:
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


def _fetch_event(conn, booking_id: int) -> dict:
    row = conn.execute(
        """
        SELECT b.id, b.court_id, b.category_id, b.title, b.start, b.end,
               b.series_id, b.recurrence_rule, b.recurrence_end, c.color, c.name AS category_name
        FROM bookings b
        JOIN categories c ON c.id = b.category_id
        WHERE b.id = ?
        """,
        (booking_id,),
    ).fetchone()
    return _row_to_event(row)


def _naive_local(dt: datetime) -> datetime:
    if dt.tzinfo is not None:
        return dt.astimezone().replace(tzinfo=None)
    return dt


def _find_conflict(
    conn,
    court_id: int,
    start: datetime,
    end: datetime,
    exclude_ids: list[int] | None = None,
) -> tuple[datetime, datetime] | None:
    query = "SELECT id, start, end FROM bookings WHERE court_id = ?"
    params: list = [court_id]
    if exclude_ids:
        placeholders = ",".join("?" * len(exclude_ids))
        query += f" AND id NOT IN ({placeholders})"
        params.extend(exclude_ids)

    start = _naive_local(start)
    end = _naive_local(end)
    rows = conn.execute(query, params).fetchall()
    for row in rows:
        existing_start = _parse_dt(row["start"])
        existing_end = _parse_dt(row["end"])
        if start < existing_end and end > existing_start:
            return existing_start, existing_end
    return None


def _conflict_message(conflict: tuple[datetime, datetime]) -> str:
    existing_start, existing_end = conflict
    date_label = existing_start.strftime("%d.%m.%Y")
    return (
        f"Platz ist am {date_label} bereits belegt "
        f"({_format_time_range(existing_start, existing_end)})."
    )


def _expand_weekly(start: datetime, end: datetime, recurrence_end: datetime) -> list[tuple[datetime, datetime]]:
    duration = end - start
    instances: list[tuple[datetime, datetime]] = []
    current_start = start
    while current_start.date() <= recurrence_end.date():
        instances.append((current_start, current_start + duration))
        current_start += timedelta(weeks=1)
    return instances


def list_bookings(start: datetime | None = None, end: datetime | None = None) -> list[dict]:
    query = """
        SELECT b.id, b.court_id, b.category_id, b.title, b.start, b.end,
               b.series_id, b.recurrence_rule, c.color, c.name AS category_name
        FROM bookings b
        JOIN categories c ON c.id = b.category_id
    """
    params: list = []
    if start is not None and end is not None:
        query += " WHERE b.start < ? AND b.end > ?"
        params.extend([end.isoformat(), start.isoformat()])

    query += " ORDER BY b.start"

    with get_connection() as conn:
        rows = conn.execute(query, params).fetchall()
    return [_row_to_event(row) for row in rows]


def create_booking(data: BookingCreate) -> dict:
    if data.end <= data.start:
        raise ValueError("Endzeit muss nach Startzeit liegen.")

    instances = [(data.start, data.end)]
    series_id = None
    recurrence_rule = None
    recurrence_end_iso = None

    if data.recurrence == "weekly":
        series_id = str(uuid.uuid4())
        recurrence_rule = "FREQ=WEEKLY"
        recurrence_end_iso = data.recurrence_end.isoformat()
        instances = _expand_weekly(data.start, data.end, data.recurrence_end)

    with get_connection() as conn:
        for start, end in instances:
            conflict = _find_conflict(conn, data.court_id, start, end)
            if conflict:
                raise BookingConflictError(_conflict_message(conflict))

        created_ids: list[int] = []
        first_event = None
        for start, end in instances:
            cursor = conn.execute(
                """
                INSERT INTO bookings
                    (court_id, category_id, title, start, end,
                     recurrence_rule, recurrence_end, series_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    data.court_id,
                    data.category_id,
                    data.title.strip(),
                    _naive_local(start).isoformat(),
                    _naive_local(end).isoformat(),
                    recurrence_rule,
                    recurrence_end_iso,
                    series_id,
                ),
            )
            created_ids.append(cursor.lastrowid)
            if first_event is None:
                first_event = _fetch_event(conn, cursor.lastrowid)

        history_service.log_action(
            conn,
            "created",
            booking_id=created_ids[0],
            series_id=series_id,
            new_data={
                "booking_ids": created_ids,
                "series_id": series_id,
            },
        )

    return first_event


def _get_series_rows(conn, series_id: str) -> list:
    return conn.execute(
        """
        SELECT id, court_id, category_id, title, start, end,
               series_id, recurrence_rule, recurrence_end
        FROM bookings
        WHERE series_id = ?
        ORDER BY start
        """,
        (series_id,),
    ).fetchall()


def update_booking(booking_id: int, data: BookingUpdate) -> dict | None:
    if data.end <= data.start:
        raise ValueError("Endzeit muss nach Startzeit liegen.")

    with get_connection() as conn:
        existing = conn.execute(
            """
            SELECT id, court_id, category_id, title, start, end,
                   series_id, recurrence_rule, recurrence_end
            FROM bookings WHERE id = ?
            """,
            (booking_id,),
        ).fetchone()
        if existing is None:
            return None

        if data.scope == "series" and existing["series_id"]:
            series_rows = _get_series_rows(conn, existing["series_id"])
            old_snapshots = [_serialize_row(row) for row in series_rows]
            exclude_ids = [row["id"] for row in series_rows]
            duration = data.end - data.start

            for row in series_rows:
                old_start = _parse_dt(row["start"])
                new_start = datetime.combine(old_start.date(), data.start.time())
                new_end = new_start + duration
                conflict = _find_conflict(
                    conn, data.court_id, new_start, new_end, exclude_ids=exclude_ids
                )
                if conflict:
                    raise BookingConflictError(_conflict_message(conflict))

            for row in series_rows:
                old_start = _parse_dt(row["start"])
                new_start = datetime.combine(old_start.date(), data.start.time())
                new_end = new_start + duration
                conn.execute(
                    """
                    UPDATE bookings
                    SET court_id = ?, category_id = ?, title = ?, start = ?, end = ?
                    WHERE id = ?
                    """,
                    (
                        data.court_id,
                        data.category_id,
                        data.title.strip(),
                        _naive_local(new_start).isoformat(),
                        _naive_local(new_end).isoformat(),
                        row["id"],
                    ),
                )

            history_service.log_action(
                conn,
                "updated",
                booking_id=booking_id,
                series_id=existing["series_id"],
                old_data=old_snapshots,
                new_data={"series_id": existing["series_id"], "scope": "series"},
            )
            return _fetch_event(conn, booking_id)

        conflict = _find_conflict(
            conn, data.court_id, data.start, data.end, exclude_ids=[booking_id]
        )
        if conflict:
            raise BookingConflictError(_conflict_message(conflict))

        history_service.log_action(
            conn,
            "updated",
            booking_id=booking_id,
            series_id=existing["series_id"],
            old_data=_serialize_row(existing),
            new_data={
                "court_id": data.court_id,
                "category_id": data.category_id,
                "title": data.title.strip(),
                "start": data.start.isoformat(),
                "end": data.end.isoformat(),
            },
        )

        conn.execute(
            """
            UPDATE bookings
            SET court_id = ?, category_id = ?, title = ?, start = ?, end = ?
            WHERE id = ?
            """,
            (
                data.court_id,
                data.category_id,
                data.title.strip(),
                _naive_local(data.start).isoformat(),
                _naive_local(data.end).isoformat(),
                booking_id,
            ),
        )
        return _fetch_event(conn, booking_id)


def delete_booking(booking_id: int, scope: str = "single") -> bool:
    with get_connection() as conn:
        existing = conn.execute(
            """
            SELECT id, court_id, category_id, title, start, end,
                   series_id, recurrence_rule, recurrence_end
            FROM bookings WHERE id = ?
            """,
            (booking_id,),
        ).fetchone()
        if existing is None:
            return False

        if scope == "series" and existing["series_id"]:
            series_rows = _get_series_rows(conn, existing["series_id"])
            snapshots = [_serialize_row(row) for row in series_rows]
            conn.execute(
                "DELETE FROM bookings WHERE series_id = ?",
                (existing["series_id"],),
            )
            history_service.log_action(
                conn,
                "deleted",
                booking_id=booking_id,
                series_id=existing["series_id"],
                old_data=snapshots,
            )
            return True

        history_service.log_action(
            conn,
            "deleted",
            booking_id=booking_id,
            series_id=existing["series_id"],
            old_data=_serialize_row(existing),
        )
        cursor = conn.execute("DELETE FROM bookings WHERE id = ?", (booking_id,))
        return cursor.rowcount > 0
