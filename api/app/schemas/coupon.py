import re
from datetime import datetime
from decimal import Decimal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class CouponCreate(BaseModel):
    """Exatamente um entre `percent` e `amount_off` (nunca os dois, nunca nenhum)."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=3, max_length=20)
    percent: int | None = Field(default=None, ge=1, le=100)
    amount_off: Decimal | None = Field(default=None, gt=0, le=100000)
    max_uses: int | None = Field(default=None, ge=1, le=100000)
    max_uses_per_user: int | None = Field(default=None, ge=1, le=1000)
    expires_at: AwareDatetime | None = None

    @field_validator("code")
    @classmethod
    def normalize(cls, value: str) -> str:
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]{3,20}", value):
            raise ValueError("Use só letras, números, hífen ou sublinhado (3 a 20 caracteres)")
        return value

    @model_validator(mode="after")
    def exactly_one_discount(self) -> "CouponCreate":
        if (self.percent is None) == (self.amount_off is None):
            raise ValueError("Informe um desconto percentual OU um valor fixo em R$, nunca os dois")
        return self


class CouponRead(BaseModel):
    id: int
    code: str
    percent: int | None
    amount_off: Decimal | None
    max_uses: int | None
    max_uses_per_user: int | None
    used: int
    expires_at: datetime | None
    active: bool


class CouponApply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=20)


class CouponQuote(BaseModel):
    code: str
    percent: int | None
    amount_off: Decimal | None
    original: Decimal
    final: Decimal
