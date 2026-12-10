"""Arquivo .ics (iCalendar) de um evento: abre no Google Agenda, Apple Calendar e Outlook."""
from datetime import UTC, datetime

from app.core.config import settings
from app.models import Event

CRLF = "\r\n"


def _esc(text: str) -> str:
    """Escape de texto do iCalendar (RFC 5545): barra, ponto e vírgula, vírgula e quebras de linha."""
    text = text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
    return text.replace("\r\n", "\\n").replace("\n", "\\n")


def _fmt(value: datetime) -> str:
    return value.astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")


def event_ics(event: Event) -> str:
    a = event.address
    place = ", ".join(p for p in (a.street, a.house_number, a.district, a.city, a.uf) if p)
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Sport Agora//PT-BR",
        "CALSCALE:GREGORIAN",
        "BEGIN:VEVENT",
        f"UID:evento-{event.id}@sportagora",
        f"DTSTAMP:{_fmt(datetime.now(UTC))}",
        f"DTSTART:{_fmt(event.starts_at)}",
        f"DTEND:{_fmt(event.ends_at)}",
        f"SUMMARY:{_esc(event.title)}",
        f"DESCRIPTION:{_esc((event.description or '')[:500])}",
        f"LOCATION:{_esc(place)}",
        f"URL:{settings.frontend_url}/events/{event.id}",
        "END:VEVENT",
        "END:VCALENDAR",
    ]
    return CRLF.join(lines) + CRLF
