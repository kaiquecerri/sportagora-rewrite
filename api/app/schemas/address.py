from pydantic import BaseModel, ConfigDict, Field, field_validator


class AddressIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    uf: str = Field(min_length=2, max_length=2)
    city: str = Field(min_length=2, max_length=60)
    cep: str | None = Field(default=None, pattern=r"^\d{8}$")
    street: str = Field(min_length=2, max_length=100)
    district: str | None = Field(default=None, max_length=100)
    house_number: str | None = Field(default=None, max_length=6)
    complement: str | None = Field(default=None, max_length=100)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)

    # mode="before": normaliza ANTES de checar min/max_length
    @field_validator("uf", mode="before")
    @classmethod
    def uf_upper_letters(cls, value):
        if not isinstance(value, str):
            return value
        value = value.strip().upper()
        if not value.isalpha():
            raise ValueError("UF deve conter apenas letras")
        return value

    @field_validator("city", "street", mode="before")
    @classmethod
    def city_strip(cls, value):
        return value.strip() if isinstance(value, str) else value


class AddressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    uf: str | None
    city: str | None
    cep: str | None
    street: str | None
    district: str | None
    house_number: str | None
    complement: str | None
    latitude: float | None
    longitude: float | None
