from app.database import get_connection
from app.schemas import FeedbackCreate


def create_feedback(data: FeedbackCreate) -> dict:
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO feedback (name, message)
            VALUES (?, ?)
            """,
            (data.name.strip() if data.name else None, data.message.strip()),
        )
        row = conn.execute(
            """
            SELECT id, name, message, created_at
            FROM feedback WHERE id = ?
            """,
            (cursor.lastrowid,),
        ).fetchone()
    return {
        "id": row["id"],
        "name": row["name"],
        "message": row["message"],
        "created_at": row["created_at"],
    }


def list_feedback(limit: int = 200) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, name, message, created_at
            FROM feedback
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [
        {
            "id": row["id"],
            "name": row["name"],
            "message": row["message"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
