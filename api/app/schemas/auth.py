from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.passwords import check_strength


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class Message(BaseModel):
    message: str


class EmailIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: EmailStr

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()


class LinkToken(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(min_length=20, max_length=200)


class ResetPasswordIn(LinkToken):
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def strong(cls, value: str) -> str:
        check_strength(value)
        return value


class EmailChangeIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    new_email: EmailStr
    current_password: str = Field(min_length=1, max_length=128)

    @field_validator("new_email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.lower()
