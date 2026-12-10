from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    Text,
    func,
    text,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.address import Address
    from app.models.sport import Sport


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="dates"),
        # Sem isso, a busca de eventos "em andamento ou futuros" (home, sitemap, painel) precisa
        # varrer o histórico inteiro, evento por evento, até achar o primeiro que ainda não
        # terminou: com o catálogo crescendo, cada consulta fica mais lenta para sempre. Com um
        # teto de duração, essas consultas limitam a busca a MAX_EVENT_DURATION atrás de agora,
        # o que o banco usa para pular direto para lá (veja `upcoming_floor` em services/events.py).
        CheckConstraint("ends_at - starts_at <= interval '30 days'", name="max_duration"),
        Index("idx_events_user_id", "user_id"),
        Index("idx_events_address_id", "address_id"),
        Index("idx_events_starts", "starts_at"),
        Index("idx_events_sport_starts", "sport_id", "starts_at"),
        Index(
            "idx_events_upcoming",
            "starts_at",
            "id",
            postgresql_include=["ends_at"],
            postgresql_where=text("active"),
        ),
        Index(
            "idx_events_title_trgm",
            "title",
            postgresql_using="gin",
            postgresql_ops={"title": "gin_trgm_ops"},
        ),
    )
    
    id: Mapped[int] = mapped_column (
        BigInteger, Identity(always=True), primary_key=True
    )
    user_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="RESTRICT")
    )
    sport_id: Mapped[int] = mapped_column(
        SmallInteger, ForeignKey("sports.id", ondelete="RESTRICT")
    )
    address_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("address.id", ondelete="RESTRICT")
    )
    title: Mapped[str] = mapped_column(String(100))
    description: Mapped[str] = mapped_column(Text)
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), onupdate=func.now()
        )
    active: Mapped[bool] = mapped_column(Boolean, server_default=true())
    banner: Mapped[str | None] = mapped_column(String(255))

    # lazy="raise": esquecer o joinedload vira erro (e não uma query N+1 escondida)
    sport: Mapped["Sport"] = relationship(lazy="raise")
    address: Mapped["Address"] = relationship(lazy="raise")
