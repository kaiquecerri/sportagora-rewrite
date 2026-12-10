import re
from datetime import datetime
from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class CouponCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=3, max_length=20)
    percent: int = Field(ge=1, le=100)
    max_uses: int | None = Field(default=None, ge=1, le=100000)
    expires_at: AwareDatetime | None = None

    @field_validator("code")
    @classmethod
    def normalize(cls, value: str) -> str:
        value = value.strip().upper()
        if not re.fullmatch(r"[A-Z0-9_-]{3,20}", value):
            raise ValueError("Use só letras, números, hífen ou sublinhado (3 a 20 caracteres)")
        return value


class CouponRead(BaseModel):
    id: int
    code: str
    percent: int
    max_uses: int | None
    used: int
    expires_at: datetime | None
    active: bool


class CouponApply(BaseModel):
    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1, max_length=20)


class CouponQuote(BaseModel):
    code: str
    percent: int
    original: Decimal
    final: Decimal
