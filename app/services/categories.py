from app.database import get_connection


def list_categories() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name, color FROM categories ORDER BY id"
        ).fetchall()
    return [
        {"id": row["id"], "name": row["name"], "color": row["color"]} for row in rows
    ]
