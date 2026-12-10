"""Provedores de pagamento atrás de uma interface pequena.

- FakeProvider: desenvolvimento e testes (nada sai da máquina; a aprovação é simulada).
- MercadoPagoProvider: Checkout Pro (página hospedada: o cartão nunca passa pelo nosso servidor).
"""
import uuid
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

import httpx

from app.core.config import settings
from app.core.exceptions import PaymentProviderError

MP_API = "https://api.mercadopago.com"


@dataclass
class Checkout:
    ref: str
    url: str


@dataclass
class RemotePayment:
    id: str
    status: str  # approved | pending | refunded | rejected | cancelled ...
    external_reference: str
    amount: Decimal


class FakeProvider:
    name = "fake"

    def create_checkout(self, *, payment_id: int, title: str, amount: Decimal, payer_email: str,
                        expires_at: datetime, return_path: str = "/me/registrations") -> Checkout:
        return Checkout(ref=f"fake-{payment_id}", url=f"{settings.frontend_url}/pay/fake/{payment_id}")

    def fetch(self, provider_payment_id: str) -> RemotePayment:
        raise PaymentProviderError("O provedor de teste não tem consulta remota")

    def refund(self, provider_payment_id: str) -> None:
        return None


class MercadoPagoProvider:
    name = "mercadopago"

    def __init__(self, transport: httpx.BaseTransport | None = None):
        self._transport = transport

    def _client(self) -> httpx.Client:
        return httpx.Client(
            base_url=MP_API,
            headers={"Authorization": f"Bearer {settings.mp_access_token}"},
            timeout=10,
            transport=self._transport,
        )

    def create_checkout(self, *, payment_id: int, title: str, amount: Decimal, payer_email: str,
                        expires_at: datetime, return_path: str = "/me/registrations") -> Checkout:
        back = f"{settings.frontend_url}{return_path}"
        body = {
            "items": [{"title": title[:250], "quantity": 1, "unit_price": float(amount), "currency_id": "BRL"}],
            # sem "payer": e-mail real do usuario + credencial de teste causa o erro "uma das partes e de teste"
            "external_reference": str(payment_id),
            "notification_url": f"{settings.public_api_url}/payments/webhook?token={settings.payment_webhook_token}",
            "back_urls": {"success": back, "failure": back, "pending": back},
            "auto_return": "approved",
            "expires": True,
            "expiration_date_to": expires_at.isoformat(timespec="milliseconds"),
        }
        try:
            with self._client() as client:
                r = client.post("/checkout/preferences", json=body)
            r.raise_for_status()
            data = r.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise PaymentProviderError("Não foi possível iniciar o pagamento agora") from exc
        # credencial de teste (TEST-...) abre o checkout de teste; a de produção, o real
        url = data.get("sandbox_init_point") if settings.mp_access_token.startswith("TEST-") else None
        return Checkout(ref=str(data["id"]), url=url or data["init_point"])

    def fetch(self, provider_payment_id: str) -> RemotePayment:
        try:
            with self._client() as client:
                r = client.get(f"/v1/payments/{provider_payment_id}")
            r.raise_for_status()
            d = r.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise PaymentProviderError("Não foi possível consultar o pagamento") from exc
        return RemotePayment(
            id=str(d["id"]),
            status=d["status"],
            external_reference=str(d.get("external_reference") or ""),
            amount=Decimal(str(d["transaction_amount"])),
        )

    def refund(self, provider_payment_id: str) -> None:
        try:
            with self._client() as client:
                r = client.post(
                    f"/v1/payments/{provider_payment_id}/refunds",
                    headers={"X-Idempotency-Key": str(uuid.uuid4())},
                    json={},
                )
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise PaymentProviderError("O provedor não conseguiu fazer o estorno") from exc


def get_provider():
    if settings.payment_provider == "mercadopago":
        return MercadoPagoProvider()
    return FakeProvider()
