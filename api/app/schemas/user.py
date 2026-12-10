from datetime import date, datetime
from typing import Annotated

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
from app.models.user import PermissionType

MIN_AGE = 14


def years_between(born: date, today: date) -> int:
    years = today.year - born.year
    if (today.month, today.day) < (born.month, born.day):  # ainda não fez aniversário este ano
        years -= 1
    return years


def check_birth_date(value: date | None) -> date | None:
    if value is None:
        return value
    today = date.today()
    if value > today:
        raise ValueError("A data de nascimento não pode ser futura")
    if years_between(value, today) < MIN_AGE:
        raise ValueError(f"É preciso ter pelo menos {MIN_AGE} anos para usar o Sport Agora")
    return value


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=60)]

class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Name
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    birth_date: date | None = None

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

class UserRegister(UserCreate):
    """Cadastro pelo site: a data de nascimento é obrigatória (idade mínima de 14 anos).

    Contas criadas pelo sistema (ex.: o admin inicial) usam UserCreate, onde ela é opcional.
    """

    birth_date: date
    accept_terms: bool
    referral_code: str | None = Field(default=None, max_length=20)

    @field_validator("accept_terms")
    @classmethod
    def must_accept(cls, value: bool) -> bool:
        if not value:
            raise ValueError("É preciso aceitar os Termos de uso e a Política de privacidade")
        return value


class UserUpdate(BaseModel):
    """PATCH /users/me: só o que vier no corpo é alterado."""

    model_config = ConfigDict(extra="forbid")

    # o e-mail NÃO está aqui: trocar de e-mail exige senha e confirmação (POST /users/me/email)
    name: Name | None = None
    birth_date: date | None = None

    @field_validator("birth_date")
    @classmethod
    def birth_date_min_age(cls, value: date | None) -> date | None:
        return check_birth_date(value)


class PlanRead(BaseModel):
    code: str
    name: str
    price: str
    max_events: int | None
    days: int


class MyPlan(BaseModel):
    plan: PlanRead
    expires_at: datetime | None
    active_events: int


class PlanCheckoutIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    plan: str = Field(min_length=1, max_length=12)


class AccountDelete(BaseModel):
    """Exclusão da própria conta: exige a senha (e a confirmação explícita)."""

    model_config = ConfigDict(extra="forbid")

    password: str = Field(min_length=1, max_length=128)


class PasswordChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        check_strength(value)
        return value


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    permission: PermissionType
    birth_date: date | None = None
    icon: str | None = None
    banner: str | None = None
    created_at: datetime
