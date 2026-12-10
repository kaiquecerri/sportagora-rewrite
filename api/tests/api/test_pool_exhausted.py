"""Quando o pool de conexões do banco esgota (pico de acessos), a API responde 503 limpo
em vez de deixar a exceção do SQLAlchemy subir como um 500 cru (veja main.py)."""
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from app.api.routes import events as events_routes


def test_pool_timeout_becomes_clean_503(client, monkeypatch):
    def boom(*a, **k):
        raise PoolTimeoutError("QueuePool limit of size 10 overflow 10 reached, connection timed out")

    monkeypatch.setattr(events_routes.events_service, "list_events", boom)

    r = client.get("/events")

    assert r.status_code == 503
    assert r.headers["retry-after"] == "2"
    assert "tente novamente" in r.json()["detail"].lower()
