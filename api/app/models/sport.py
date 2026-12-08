from sqlalchemy import Identity, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Sport(Base):
    __tablename__ = "sports"

    id: Mapped[int] = mapped_column(
        SmallInteger, Identity(always=True), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(30), unique = True)
    icon: Mapped[str | None] = mapped_column(String(255))
    banner: Mapped[str | None] = mapped_column(String(255))
