from datetime import date, datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.core.passwords import check_strength
from app.models.user import AccountStatus, PermissionType
from app.schemas.address import AddressRead
from app.schemas.sport import SportRead
from app.schemas.user import Name, check_birth_date


class AdminUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    permission: PermissionType
    status: AccountStatus
    birth_date: date | None = None
    icon: str | None = None
    email_verified_at: datetime | None = None
    created_at: datetime
    events_count: int = 0
    registrations_count: int = 0


class AdminUserPage(BaseModel):
    items: list[AdminUserRead]
    total: int
    limit: int
    offset: int


class AdminUserFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] = None
    permission: PermissionType | None = None
    status: AccountStatus | None = None
    limit: int = Field(default=10, ge=1, le=50)
    offset: int = Field(default=0, ge=0, le=100_000)


class AdminUserCreate(BaseModel):
    """Conta criada pelo administrador: já nasce ativa e com e-mail confirmado."""

    model_config = ConfigDict(extra="forbid")

    name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    birth_date: date | None = None
    permission: PermissionType = PermissionType.COMUM

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()

    @field_validator("birth_date")
    @classmethod
    def birth_date_min_age(cls, value: date | None) -> date | None:
        return check_birth_date(value)

    @model_validator(mode="after")
    def strong_password(self):
        check_strength(self.password, email=self.email, name=self.name)
        return self


class AdminUserUpdate(BaseModel):
    """PATCH: só o que vier no corpo é alterado. `password` (opcional) redefine a senha."""

    model_config = ConfigDict(extra="forbid")

    name: Name | None = None
    email: EmailStr | None = None
    birth_date: date | None = None
    permission: PermissionType | None = None
    status: AccountStatus | None = None
    password: str | None = Field(default=None, min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str | None) -> str | None:
        return value.lower() if value else value

    @field_validator("birth_date")
    @classmethod
    def birth_date_min_age(cls, value: date | None) -> date | None:
        return check_birth_date(value)

    @field_validator("status")
    @classmethod
    def status_is_manageable(cls, value: AccountStatus | None) -> AccountStatus | None:
        if value is AccountStatus.EXCLUIDA:
            raise ValueError("Para excluir a conta, use a opção de excluir")
        return value


class OwnerRead(BaseModel):
    id: int
    name: str
    email: str


class AdminEventRead(BaseModel):
    id: int
    title: str
    starts_at: datetime
    ends_at: datetime
    active: bool
    banner: str | None
    sport: SportRead
    address: AddressRead
    owner: OwnerRead
    tickets_sold: int


class AdminEventPage(BaseModel):
    items: list[AdminEventRead]
    total: int
    limit: int
    offset: int


class AdminEventFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    q: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)] = None
    sport_id: int | None = Field(default=None, ge=1)
    state: str = Field(default="all", pattern="^(all|active|inactive)$")
    limit: int = Field(default=10, ge=1, le=50)
    offset: int = Field(default=0, ge=0, le=100_000)


class AdminStats(BaseModel):
    users: int
    organizers: int
    admins: int
    events_active: int
    events_upcoming: int
    registrations: int
    sports: int
    reports_open: int = 0
    places_pending: int = 0


class SportCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=30)]


class SportUpdate(SportCreate):
    pass


class BatchResult(BaseModel):
    done: int
    failed: list[int]


class ReportBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=100)
    action: Literal["dismiss", "remove_event"]


class UserBatch(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ids: list[int] = Field(min_length=1, max_length=100)
    status: AccountStatus


class SportSuggestionRead(BaseModel):
    id: int
    name: str
    status: str
    user_name: str
    created_at: datetime


class SportSuggestionPage(BaseModel):
    items: list[SportSuggestionRead]
    total: int
    limit: int
    offset: int


class SportSuggestionAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["approve", "reject"]
