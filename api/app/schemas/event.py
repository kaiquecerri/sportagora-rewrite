from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Literal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

from app.core.html import sanitize_html, visible_text
from app.schemas.address import AddressIn, AddressRead
from app.schemas.sport import SportRead


def _must_be_future(value: datetime | None) -> datetime | None:
    if value is not None and value <= datetime.now(UTC):
        raise ValueError("A data de início deve estar no futuro")
    return value


# Teto de duração de um evento (também é uma restrição no banco, veja models/event.py): mantém as
# consultas de "eventos em andamento ou futuros" rápidas mesmo com o catálogo crescendo bastante.
MAX_EVENT_DURATION = timedelta(days=30)


def _within_max_duration(starts_at: datetime, ends_at: datetime) -> None:
    if ends_at - starts_at > MAX_EVENT_DURATION:
        raise ValueError(f"O evento não pode durar mais que {MAX_EVENT_DURATION.days} dias")


def _strip_not_empty(value: str | None) -> str | None:
    if value is None:
        return value
    value = value.strip()
    if not value:
        raise ValueError("Não pode ficar vazio")
    return value


def _clean_description(value: str | None) -> str | None:
    """A descrição é HTML: sanitiza e exige que sobre algum texto visível."""
    if value is None:
        return value
    cleaned = sanitize_html(value)
    if not visible_text(cleaned):
        raise ValueError("Não pode ficar vazio")
    return cleaned


class RepeatIn(BaseModel):
    """Cria cópias futuras de um evento (mesmos dados e ingressos, sem vendas)."""

    model_config = ConfigDict(extra="forbid")

    frequency: Literal["semanal", "quinzenal", "mensal"]
    count: int = Field(ge=1, le=12)


class EventCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sport_id: int = Field(gt=0)
    title: str = Field(min_length=3, max_length=100)
    description: str = Field(min_length=1, max_length=20000)
    starts_at: AwareDatetime
    ends_at: AwareDatetime
    address: AddressIn

    @field_validator("title")
    @classmethod
    def strip_text(cls, value: str) -> str:
        return _strip_not_empty(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str) -> str:
        return _clean_description(value)

    @field_validator("starts_at")
    @classmethod
    def starts_in_future(cls, value: datetime) -> datetime:
        return _must_be_future(value)

    @model_validator(mode="after")
    def ends_after_start(self) -> "EventCreate":
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at deve ser maior que starts_at")
        _within_max_duration(self.starts_at, self.ends_at)
        return self


class EventUpdate(BaseModel):
    """PATCH: só o que vier no corpo é alterado (null = não alterar)."""

    model_config = ConfigDict(extra="forbid")

    sport_id: int | None = Field(default=None, gt=0)
    title: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, min_length=1, max_length=20000)
    starts_at: AwareDatetime | None = None
    ends_at: AwareDatetime | None = None
    address: AddressIn | None = None

    @field_validator("title")
    @classmethod
    def strip_text(cls, value: str | None) -> str | None:
        return _strip_not_empty(value)

    @field_validator("description")
    @classmethod
    def clean_description(cls, value: str | None) -> str | None:
        return _clean_description(value)

    @field_validator("starts_at")
    @classmethod
    def starts_in_future(cls, value: datetime | None) -> datetime | None:
        return _must_be_future(value)

    @model_validator(mode="after")
    def ends_after_start(self) -> "EventUpdate":
        if self.starts_at and self.ends_at:
            if self.ends_at <= self.starts_at:
                raise ValueError("ends_at deve ser maior que starts_at")
            _within_max_duration(self.starts_at, self.ends_at)
        return self


class EventFilters(BaseModel):
    """Query string do GET /events."""

    model_config = ConfigDict(extra="forbid")

    sport_id: int | None = Field(default=None, gt=0)
    uf: str | None = Field(default=None, min_length=2, max_length=2)
    city: str | None = Field(default=None, min_length=1, max_length=60)
    q: str | None = Field(default=None, min_length=1, max_length=100)
    starts_from: AwareDatetime | None = None
    starts_to: AwareDatetime | None = None
    limit: int = Field(default=20, ge=1, le=50)
    # teto do deslocamento: páginas muito fundas custam caro e ninguém navega até lá (use os filtros)
    offset: int = Field(default=0, ge=0, le=10_000)

    @model_validator(mode="after")
    def valid_range(self) -> "EventFilters":
        if self.starts_from and self.starts_to and self.starts_to < self.starts_from:
            raise ValueError("starts_to deve ser maior ou igual a starts_from")
        return self


class EventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    description: str
    starts_at: datetime
    ends_at: datetime
    created_at: datetime
    updated_at: datetime | None
    active: bool
    banner: str | None = None
    sport: SportRead
    address: AddressRead
    # só preenchidos nas listagens (cards): menor preço e vagas restantes
    min_price: Decimal | None = None
    spots_left: int | None = None


class EventPage(BaseModel):
    items: list[EventRead]
    total: int
    limit: int
    offset: int
