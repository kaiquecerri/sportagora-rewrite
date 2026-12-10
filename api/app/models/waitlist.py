from datetime import datetime

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class WaitlistEntry(Base):
    """Pessoa na fila de um ingresso esgotado (ordem de chegada = ordem do id)."""

    __tablename__ = "waitlist_entries"
    __table_args__ = (
        UniqueConstraint("ticket_id", "user_id", name="uq_waitlist_ticket_user"),
        Index("idx_waitlist_ticket_id", "ticket_id", "id"),
        Index("idx_waitlist_user", "user_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    ticket_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tickets.id", ondelete="CASCADE"))
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    # Preenchidos quando abre uma vaga (só ingresso grátis: o pago já tem um prazo parecido, o
    # tempo para pagar). Enquanto isso, a vaga fica reservada para esta pessoa: ninguém mais a vê.
    offered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    claim_deadline: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
