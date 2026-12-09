"""Envio SMTP: conecta por IPv4 e valida o certificado."""
import socket
import ssl

from app.core.config import settings
from app.services import mailer


def test_smtp_connects_over_ipv4_and_verifies_tls(monkeypatch):
    seen = {}

    class FakeSMTP(mailer._IPv4SMTP):
        def __init__(self, host, port, timeout):
            seen["args"] = (host, port)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def starttls(self, context=None):
            seen["ctx"] = context

        def login(self, u, p):
            seen["login"] = (u, p)

        def send_message(self, msg):
            seen["to"] = msg["To"]

    monkeypatch.setattr(mailer, "_IPv4SMTP", FakeSMTP)
    monkeypatch.setattr(settings, "smtp_user", "u@x.com")
    monkeypatch.setattr(settings, "smtp_password", "pw")
    monkeypatch.setattr(settings, "smtp_starttls", True)
    mailer._send_smtp(mailer.Mail(to="a@b.com", subject="s", text="t", html="<p>t</p>"))
    assert seen["ctx"].verify_mode == ssl.CERT_REQUIRED and seen["to"] == "a@b.com"


def test_get_socket_asks_only_for_ipv4(monkeypatch):
    calls = {}

    def fake_getaddrinfo(host, port, family, type_):
        calls["family"] = family
        return [(family, type_, 6, "", ("203.0.113.9", port))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    monkeypatch.setattr(socket, "create_connection", lambda addr, timeout, src: calls.setdefault("addr", addr))
    smtp = mailer._IPv4SMTP.__new__(mailer._IPv4SMTP)
    smtp.source_address = None
    smtp._get_socket("smtp.gmail.com", 587, 5)
    assert calls["family"] == socket.AF_INET and calls["addr"] == ("203.0.113.9", 587)
