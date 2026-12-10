"""SEO: sitemap.xml dinâmico e página de evento pré-renderizada para robôs (Google, WhatsApp, Facebook…)."""
import json
from datetime import UTC, datetime
from html import escape as h
from xml.sax.saxutils import escape

from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.api.deps import DbSession
from app.core.config import settings
from app.core.exceptions import EventNotFoundError
from app.core.html import visible_text
from app.models import Event, Ticket
from app.services import events as events_service

router = APIRouter(tags=["seo"], include_in_schema=False)

STATIC_PAGES = ["/", "/pratique", "/planos", "/termos", "/privacidade", "/register", "/login"]


@router.get("/sitemap.xml")
def sitemap(db: DbSession):
    base = settings.frontend_url.rstrip("/")
    events = db.execute(
        select(Event.id, Event.updated_at)
        .where(
            Event.active.is_(True),
            Event.ends_at > datetime.now(UTC),
            Event.starts_at >= events_service.upcoming_floor(),
        )
        .order_by(Event.id.desc())
        .limit(5000)
    ).all()
    urls = [f"<url><loc>{escape(base + p)}</loc></url>" for p in STATIC_PAGES]
    for event_id, updated in events:
        lastmod = f"<lastmod>{updated.date().isoformat()}</lastmod>" if updated else ""
        urls.append(f"<url><loc>{escape(f'{base}/events/{event_id}')}</loc>{lastmod}</url>")
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    return Response(xml, media_type="application/xml")


@router.get("/seo/events/{event_id}")
def event_page_for_bots(event_id: int, db: DbSession):
    """HTML mínimo com título, descrição, Open Graph e dados estruturados (schema.org/Event).

    O Caddy encaminha para cá só quando o User-Agent é de um robô; pessoas continuam recebendo o app.
    """
    try:
        event = events_service.get_event(db, event_id)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado") from None
    tickets = list(db.scalars(select(Ticket).where(Ticket.event_id == event.id).order_by(Ticket.value, Ticket.id)))
    base = settings.frontend_url.rstrip("/")
    url = f"{base}/events/{event.id}"
    text = " ".join(visible_text(event.description).split())
    summary = text[:157] + "…" if len(text) > 160 else text
    city = event.address.city or ""
    uf = event.address.uf or ""
    where = ", ".join(x for x in (event.address.street, city, uf) if x)
    image = f"{base}{event.banner}" if event.banner else f"{base}/og-image.png"
    title = f"{event.title} · {event.sport.name} em {city}/{uf} | Sport Agora"
    ld = {
        "@context": "https://schema.org",
        "@type": "SportsEvent",
        "name": event.title,
        "description": summary,
        "startDate": event.starts_at.isoformat(),
        "endDate": event.ends_at.isoformat(),
        "eventStatus": "https://schema.org/EventScheduled",
        "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
        "location": {
            "@type": "Place",
            "name": event.address.street or city,
            "address": {"@type": "PostalAddress", "streetAddress": event.address.street or "", "addressLocality": city, "addressRegion": uf, "addressCountry": "BR"},
        },
        "image": [image],
        "url": url,
        "offers": [
            {"@type": "Offer", "name": t.name, "price": str(t.value), "priceCurrency": "BRL", "url": url,
             "availability": "https://schema.org/InStock" if t.quantity > t.sold else "https://schema.org/SoldOut"}
            for t in tickets
        ],
    }
    items = "".join(f"<li>{h(t.name)}: {'Grátis' if t.value == 0 else 'R$ ' + str(t.value)}</li>" for t in tickets)
    body = f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>{h(title)}</title>
<meta name="description" content="{h(summary)}">
<link rel="canonical" href="{h(url)}">
<meta property="og:type" content="website"><meta property="og:site_name" content="Sport Agora">
<meta property="og:title" content="{h(event.title)}"><meta property="og:description" content="{h(summary)}">
<meta property="og:url" content="{h(url)}"><meta property="og:image" content="{h(image)}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")}</script>
</head><body>
<h1>{h(event.title)}</h1>
<p>{h(event.sport.name)} · {h(event.starts_at.strftime("%d/%m/%Y %H:%M"))} (UTC) · {h(where)}</p>
<p>{h(text)}</p>
<h2>Ingressos</h2><ul>{items}</ul>
<p><a href="{h(url)}">Ver o evento no Sport Agora</a></p>
</body></html>"""
    return Response(body, media_type="text/html; charset=utf-8", headers={"Vary": "User-Agent", "Cache-Control": "public, max-age=300"})
