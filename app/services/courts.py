from app.database import get_connection


def list_courts() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, name FROM courts WHERE active = 1 ORDER BY id"
        ).fetchall()
    return [{"id": str(row["id"]), "title": row["name"]} for row in rows]
