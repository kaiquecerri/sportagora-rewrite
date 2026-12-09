from sqlalchemy import (
    CHAR,
    DOUBLE_PRECISION,
    BigInteger,
    Identity,
    Index,
    String,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Address(Base):
    __tablename__ = "address"
    __table_args__ = (
        Index("idx_address_uf_city", "uf", "city"),
        Index("idx_address_uf_lower_city", "uf", func.lower(text("city"))),
    )

    id: Mapped[int] = mapped_column (
        BigInteger, Identity(always=True), primary_key=True
    )
    cep: Mapped[str | None] = mapped_column(CHAR(8))
    street: Mapped[str | None] = mapped_column(String(100))
    district: Mapped[str | None] = mapped_column(String(100))
    house_number: Mapped[str | None] = mapped_column(String(6))
    complement: Mapped[str | None] = mapped_column(String(100))
    uf: Mapped[str | None] = mapped_column(CHAR(2))
    city: Mapped[str | None] = mapped_column(String(60))
    latitude: Mapped[float | None] = mapped_column(DOUBLE_PRECISION)
    longitude: Mapped[float | None] = mapped_column(DOUBLE_PRECISION)