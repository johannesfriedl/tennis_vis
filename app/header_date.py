"""German header date formatting."""

from datetime import date

from app.config import HEADER_DATE_PREFIX

_GERMAN_MONTHS = (
    "",
    "Januar",
    "Februar",
    "März",
    "April",
    "Mai",
    "Juni",
    "Juli",
    "August",
    "September",
    "Oktober",
    "November",
    "Dezember",
)


def format_german_date(value: date) -> str:
    return f"{value.day}. {_GERMAN_MONTHS[value.month]} {value.year}"


def header_date_label(value: date | None = None) -> str:
    current = value or date.today()
    return f"{HEADER_DATE_PREFIX}{format_german_date(current)}"
