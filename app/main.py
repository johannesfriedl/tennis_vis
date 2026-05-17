from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import (
    APP_TITLE,
    CLUB_NEWS_EMBED_SCALE,
    CLUB_NEWS_SITE_WIDTH,
    DAY_END_HOUR,
    DAY_START_HOUR,
    HEADER_HEIGHT_REM,
    HEADER_LOGO,
    SLOT_MINUTES,
)
from app.database import init_db
from app.schemas import BookingCreate, BookingUpdate, FeedbackCreate
from app.services import bookings as booking_service
from app.services import categories as category_service
from app.services import club_news as club_news_service
from app.services import courts as court_service
from app.services import feedback as feedback_service
from app.services import help_content as help_content_service
from app.services import history as history_service
from app.services.bookings import BookingConflictError

BASE_DIR = Path(__file__).resolve().parent.parent


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(title=APP_TITLE, lifespan=lifespan)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")

templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/courts")
def courts():
    return court_service.list_courts()


@app.get("/api/categories")
def categories():
    return category_service.list_categories()


@app.get("/api/help")
def help_page():
    return help_content_service.get_help()


@app.get("/api/feedback")
def list_feedback(limit: int = Query(default=200, ge=1, le=1000)):
    return feedback_service.list_feedback(limit=limit)


@app.post("/api/feedback", status_code=201)
def submit_feedback(data: FeedbackCreate):
    return feedback_service.create_feedback(data)


@app.get("/api/history/can-undo")
def can_undo():
    return {"can_undo": history_service.can_undo()}


@app.post("/api/history/undo")
def undo_last():
    result = history_service.undo_last()
    if result is None:
        raise HTTPException(status_code=404, detail="Keine Aktion zum Rückgängigmachen.")
    return result


@app.get("/api/club-news")
def club_news():
    return club_news_service.get_club_news_meta()


@app.get("/api/club-news/page", response_class=HTMLResponse)
def club_news_page():
    try:
        html = club_news_service.fetch_club_news_embed_html()
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502,
            detail="Vereinswebsite konnte nicht geladen werden.",
        ) from exc
    return Response(
        content=html,
        media_type="text/html; charset=utf-8",
        headers={"Cache-Control": f"public, max-age={3600}"},
    )


@app.get("/api/bookings")
def get_bookings(start: datetime | None = None, end: datetime | None = None):
    return booking_service.list_bookings(start, end)


@app.post("/api/bookings", status_code=201)
def create_booking(data: BookingCreate):
    try:
        return booking_service.create_booking(data)
    except BookingConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/bookings/{booking_id}")
def update_booking(booking_id: int, data: BookingUpdate):
    try:
        updated = booking_service.update_booking(booking_id, data)
    except BookingConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if updated is None:
        raise HTTPException(status_code=404, detail="Buchung nicht gefunden.")
    return updated


@app.delete("/api/bookings/{booking_id}", status_code=204)
def delete_booking(
    booking_id: int,
    scope: str = Query(default="single", pattern="^(single|series)$"),
):
    if not booking_service.delete_booking(booking_id, scope=scope):
        raise HTTPException(status_code=404, detail="Buchung nicht gefunden.")


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "title": APP_TITLE,
            "day_start": f"{DAY_START_HOUR:02d}:00",
            "day_end": f"{DAY_END_HOUR:02d}:00",
            "slot_duration": f"00:{SLOT_MINUTES:02d}:00",
            "day_start_hour": DAY_START_HOUR,
            "day_end_hour": DAY_END_HOUR,
            "slot_minutes": SLOT_MINUTES,
            "club_news_embed_scale": CLUB_NEWS_EMBED_SCALE,
            "club_news_site_width": CLUB_NEWS_SITE_WIDTH,
            "header_height_rem": HEADER_HEIGHT_REM,
            "header_logo": HEADER_LOGO,
        },
    )
