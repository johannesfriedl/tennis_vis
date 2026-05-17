"""Application configuration."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "data" / "tennis.db"

COURT_COUNT = 9
DAY_START_HOUR = 8
DAY_END_HOUR = 22
SLOT_MINUTES = 60

APP_TITLE = "Platzbuchung"

HEADER_HEIGHT_REM = 5
HEADER_LOGO = "/static/tc_peiting_logo.png"
HEADER_DATE_PREFIX = "Platzbuchung für den "

CLUB_NEWS_URL = "https://www.tc-peiting.de/"
CLUB_NEWS_CACHE_SECONDS = 3600

# Wix-Seitenbreite (Fallback; wird beim Laden aus HTML erkannt, falls möglich)
CLUB_NEWS_SITE_WIDTH = 980

# Skalierung nur in der extrahierten HTML-Seite (nicht am iframe im Browser)
CLUB_NEWS_EMBED_SCALE = 0.6

# Buchungskategorien: id, Name, Farbe (Hex) – hier im Sourcecode pflegen
BOOKING_CATEGORIES = [
    {"id": 1, "name": "Training", "color": "#2e7d52"},
    {"id": 2, "name": "Punktspiel", "color": "#1565c0"},
    {"id": 3, "name": "Vereinsmitglied", "color": "#6a1b9a"},
    {"id": 4, "name": "Gastspieler", "color": "#e65100"},
]

# Hilfe-Texte für das Hilfe-Fenster – hier im Sourcecode pflegen
HELP_SECTIONS = [
    {
        "title": "Platz buchen",
        "content": (
            "Wählen Sie im Kalender einen freien Zeitslot auf dem gewünschten Platz. "
            "Tragen Sie Ihren Namen ein, wählen Sie eine Kategorie und speichern Sie die Buchung."
        ),
    },
    {
        "title": "Buchung bearbeiten oder löschen",
        "content": (
            "Tippen Sie auf eine bestehende Buchung. Sie können Zeit, Dauer, Name oder Kategorie "
            "ändern oder die Buchung löschen. Bei Serienterminen können Sie nur diesen Termin "
            "oder die gesamte Serie bearbeiten."
        ),
    },
    {
        "title": "Wöchentliche Serie",
        "content": (
            "Bei einer neuen Buchung können Sie „Wöchentlich“ aktivieren und ein Enddatum der Serie "
            "wählen. Es werden dann automatisch Termine an den gleichen Wochentagen angelegt."
        ),
    },
    {
        "title": "Rückgängig",
        "content": (
            "Mit dem Pfeil-Button rechts neben „Heute“ machen Sie die letzte Änderung rückgängig "
            "(Anlegen, Bearbeiten oder Löschen). Der Button ist ausgegraut, wenn nichts "
            "rückgängig gemacht werden kann."
        ),
    },
    {
        "title": "Feedback",
        "content": (
            "Über „Feedback“ können Sie uns Anmerkungen oder Probleme mitteilen. "
            "Ihre Nachricht wird gespeichert und vom Verein ausgewertet."
        ),
    },
]
