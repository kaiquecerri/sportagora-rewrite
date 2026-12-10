from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    Integer,
    Numeric,
    SmallInteger,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TicketBatch(Base):
    """1 lote de preço de um ingresso: esgotando a quantidade, o próximo lote (position+1) assume.
    A soma das quantidades dos lotes de um ingresso é sempre igual a `tickets.quantity`."""

    __tablename__ = "ticket_batches"
    __table_args__ = (
        CheckConstraint("quantity > 0", name="quantity_positive"),
        CheckConstraint("value > 0", name="value_positive"),
        UniqueConstraint("ticket_id", "position", name="uq_ticket_batches_position"),
        Index("idx_ticket_batches_ticket", "ticket_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    ticket_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tickets.id", ondelete="CASCADE"))
    position: Mapped[int] = mapped_column(SmallInteger)
    quantity: Mapped[int] = mapped_column(Integer)
    value: Mapped[Decimal] = mapped_column(Numeric(10, 2))
