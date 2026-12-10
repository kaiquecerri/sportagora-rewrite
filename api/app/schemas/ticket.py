from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


def _strip_name(value: str | None) -> str | None:
    if value is None:
        return value
    value = value.strip()
    if not value:
        raise ValueError("Não pode ficar vazio")
    return value


class TicketCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=30)
    value: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    quantity: int = Field(ge=1, le=100_000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        return _strip_name(value)


class TicketUpdate(BaseModel):
    """PATCH: null = não alterar. `sold` nunca é editável pela API."""

    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=1, max_length=30)
    value: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    quantity: int | None = Field(default=None, ge=1, le=100_000)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str | None) -> str | None:
        return _strip_name(value)


class TicketBatchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    quantity: int = Field(ge=1, le=100_000)
    value: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


class TicketBatchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    quantity: int
    value: Decimal


class SetBatchesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # vazio: remove os lotes, volta a ser preço fixo (ticket.value)
    batches: list[TicketBatchIn] = Field(default_factory=list, max_length=10)


class TicketRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    name: str
    value: Decimal
    quantity: int
    sold: int
    # preço do PRÓXIMO ingresso a vender; igual a `value` quando o ingresso não tem lotes
    current_price: Decimal
    batches: list[TicketBatchRead] = []

    @computed_field
    @property
    def available(self) -> int:
        return self.quantity - self.sold

    @classmethod
    def build(cls, db, ticket) -> "TicketRead":
        from app.services.tickets import current_price, list_batches

        return cls(
            id=ticket.id, event_id=ticket.event_id, name=ticket.name, value=ticket.value,
            quantity=ticket.quantity, sold=ticket.sold,
            current_price=current_price(db, ticket) or ticket.value,
            batches=[TicketBatchRead.model_validate(b) for b in list_batches(db, ticket.id)],
        )
