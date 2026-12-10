"""Página de evento para robôs: meta tags, Open Graph e JSON-LD."""
import json
import re

from tests.factories import make_event, make_ticket


def test_event_page_for_bots(client, db):
    event = make_event(db, title="Pelada <b>de</b> sábado", description="<p>Traga <strong>água</strong> & chuteira</p>")
    make_ticket(db, event, name="Inteira", value=20, quantity=10)
    make_ticket(db, event, name="Livre", value=0, quantity=1).sold = 1
    db.flush()
    r = client.get(f"/seo/events/{event.id}")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert r.headers["vary"] == "User-Agent"
    html = r.text
    assert "<title>Pelada &lt;b&gt;de&lt;/b&gt; sábado" in html  # nada do título vira HTML
    assert 'property="og:title"' in html and "Traga água &amp; chuteira" in html
    assert f"/events/{event.id}" in html and "<h1>" in html
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL).group(1))
    assert ld["@type"] == "SportsEvent" and ld["name"].startswith("Pelada")
    prices = {o["name"]: (o["price"], o["availability"]) for o in ld["offers"]}
    assert prices["Inteira"] == ("20.00", "https://schema.org/InStock")
    assert prices["Livre"][1] == "https://schema.org/SoldOut"


def test_event_page_for_bots_missing_or_inactive(client, db):
    assert client.get("/seo/events/999999").status_code == 404
    assert client.get(f"/seo/events/{make_event(db, active=False).id}").status_code == 404
