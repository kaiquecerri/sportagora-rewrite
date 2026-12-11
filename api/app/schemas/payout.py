from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PayoutStatus = Literal["aguardando", "a_pagar", "quitado", "acerto"]


class EventBalance(BaseModel):
    """Quanto um evento rendeu ao organizador e quanto já foi repassado."""

    event_id: int
    title: str
    ends_at: datetime
    gross: Decimal  # soma do que os participantes pagaram (já sem estornos e com cupons)
    platform_fee: Decimal  # comissão da plataforma
    gateway_fee: Decimal  # taxa do Mercado Pago repassada ao organizador
    fee: Decimal  # platform_fee + gateway_fee
    net: Decimal  # gross - fee
    paid: Decimal  # já repassado
    balance: Decimal  # net - paid (negativo = repasse a maior: desconte do próximo)
    available_at: datetime  # a partir de quando pode ser repassado
    status: PayoutStatus


class AdminBalance(EventBalance):
    organizer_id: int
    organizer_name: str
    pix_key: str | None


class PayoutRead(BaseModel):
    id: int
    event_id: int
    event_title: str
    amount: Decimal
    note: str | None
    created_at: datetime


class PayoutCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    note: str | None = Field(default=None, max_length=200)

    @field_validator("note")
    @classmethod
    def clean(cls, value: str | None) -> str | None:
        return (value or "").strip() or None


class PixIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pix_key: str | None = Field(default=None, max_length=140)

    @field_validator("pix_key")
    @classmethod
    def clean(cls, value: str | None) -> str | None:
        return (value or "").strip() or None


class MyPayouts(BaseModel):
    platform_fee_percent: Decimal
    gateway_fee_percent: Decimal
    fee_percent: Decimal  # soma das duas
    hold_days: int
    pix_key: str | None
    events: list[EventBalance]
    payouts: list[PayoutRead]


class AdminBalancePage(BaseModel):
    items: list[AdminBalance]
    total: int
    limit: int
    offset: int


class PayoutPage(BaseModel):
    items: list[PayoutRead]
    total: int
    limit: int
    offset: int
