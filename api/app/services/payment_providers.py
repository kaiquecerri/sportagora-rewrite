"""Provedores de pagamento atrás de uma interface pequena.

- FakeProvider: desenvolvimento e testes (nada sai da máquina; a aprovação é simulada).
- MercadoPagoProvider: Checkout Pro (página hospedada: o cartão nunca passa pelo nosso servidor).
"""
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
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
    status: str  # approved | pending | refunded | rejected | cancelled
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
    """Checkout Pro via Orders API (POST /v1/orders): o comprador é levado ao `checkout_url`."""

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
        minutes = max(30, int((expires_at - datetime.now(UTC)).total_seconds() // 60) + 1)
        body = {
            "type": "online",
            "processing_mode": "manual",
            "total_amount": f"{amount:.2f}",
            "external_reference": str(payment_id),
            "expiration_time": f"PT{minutes}M",
            # sem "payer": e-mail real do usuário + credencial de teste confunde o Mercado Pago;
            # no checkout o comprador entra com a própria conta
            "items": [{"title": title[:250], "unit_price": f"{amount:.2f}", "quantity": 1}],
            "config": {"online": {"success_url": back, "failure_url": back, "pending_url": back, "auto_return": "approved"}},
        }
        try:
            with self._client() as client:
                r = client.post("/v1/orders", json=body, headers={"X-Idempotency-Key": str(uuid.uuid4())})
            r.raise_for_status()
            data = r.json()
            return Checkout(ref=str(data["id"]), url=data["checkout_url"])
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise PaymentProviderError("Não foi possível iniciar o pagamento agora") from exc

    def fetch(self, order_id: str) -> RemotePayment:
        try:
            with self._client() as client:
                r = client.get(f"/v1/orders/{order_id}")
            r.raise_for_status()
            d = r.json()
            return RemotePayment(
                id=str(d["id"]),
                status=_order_status(d.get("status", "")),
                external_reference=str(d.get("external_reference") or ""),
                amount=Decimal(str(d["total_amount"])),
            )
        except (httpx.HTTPError, ValueError, KeyError, ArithmeticError) as exc:
            raise PaymentProviderError("Não foi possível consultar o pagamento") from exc

    def refund(self, order_id: str) -> None:
        """Estorno total da order (sem corpo = devolve tudo)."""
        try:
            with self._client() as client:
                r = client.post(f"/v1/orders/{order_id}/refund", headers={"X-Idempotency-Key": str(uuid.uuid4())})
            r.raise_for_status()
        except httpx.HTTPError as exc:
            raise PaymentProviderError("O provedor não conseguiu fazer o estorno") from exc


def _order_status(status: str) -> str:
    """Traduz o status da order do Mercado Pago para o vocabulário interno."""
    if status == "processed":  # accredited ou partially_refunded: o dinheiro entrou
        return "approved"
    if status == "refunded":
        return "refunded"
    if status == "canceled":
        return "cancelled"
    if status == "failed":
        return "rejected"
    return "pending"  # created, processing, action_required


def get_provider():
    if settings.payment_provider == "mercadopago":
        return MercadoPagoProvider()
    return FakeProvider()
