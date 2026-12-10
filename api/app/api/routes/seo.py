"""sitemap.xml dinâmico: páginas públicas + um endereço por evento futuro ativo."""
from datetime import UTC, datetime
from xml.sax.saxutils import escape

from fastapi import APIRouter, Response
from sqlalchemy import select

from app.api.deps import DbSession
from app.core.config import settings
from app.models import Event

router = APIRouter(tags=["seo"], include_in_schema=False)

STATIC_PAGES = ["/", "/pratique", "/planos", "/termos", "/privacidade", "/register", "/login"]


@router.get("/sitemap.xml")
def sitemap(db: DbSession):
    base = settings.frontend_url.rstrip("/")
    events = db.execute(
        select(Event.id, Event.updated_at)
        .where(Event.active.is_(True), Event.ends_at > datetime.now(UTC))
        .order_by(Event.id.desc())
        .limit(5000)
    ).all()
    urls = [f"<url><loc>{escape(base + p)}</loc></url>" for p in STATIC_PAGES]
    for event_id, updated in events:
        lastmod = f"<lastmod>{updated.date().isoformat()}</lastmod>" if updated else ""
        urls.append(f"<url><loc>{escape(f'{base}/events/{event_id}')}</loc>{lastmod}</url>")
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    return Response(xml, media_type="application/xml")
