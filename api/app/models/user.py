import enum
from datetime import date, datetime

from sqlalchemy import BigInteger, Date, DateTime, Enum, Identity, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PermissionType(enum.StrEnum):
    COMUM = "comum"
    ORGANIZADOR = "organizador"
    ADMINISTRADOR = "administrador"


class AccountStatus(enum.StrEnum):
    DESATIVADA = "desativada"
    ATIVADA = "ativada"
    EXCLUIDA = "excluida"


def _enum_values(enum_class: type[enum.Enum]) -> list[str]:
    """Grava no banco o VALOR do enum ('comum'), e não o nome do membro ('COMUM')."""
    return [member.value for member in enum_class]


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        BigInteger, Identity(always=True), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(60))
    email: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(Text)
    birth_date: Mapped[date | None] = mapped_column(Date)
    icon: Mapped[str | None] = mapped_column(String(255))
    banner: Mapped[str | None] = mapped_column(String(255))
    permission: Mapped[PermissionType] = mapped_column(
        Enum(PermissionType, name="permission_types", values_callable=_enum_values),
        server_default=PermissionType.COMUM.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    password_changed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    plan: Mapped[str] = mapped_column(String(12), server_default="gratis")
    plan_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terms_accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    terms_version: Mapped[str | None] = mapped_column(String(10))
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    pix_key: Mapped[str | None] = mapped_column(String(140))  # onde o organizador recebe os repasses
    status: Mapped[AccountStatus] = mapped_column(
        Enum(AccountStatus, name="account_status", values_callable=_enum_values),
        server_default=AccountStatus.DESATIVADA.value,
    )

    def __repr__(self) -> str:
        return f"User(id={self.id!r}, email={self.email!r})"
