from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

Text80 = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=80)]


class PlaceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Text80
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=200)]
    city: Text80
    uf: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=2)]
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    description: Annotated[str | None, StringConstraints(strip_whitespace=True, max_length=500)] = None
    sport_ids: list[Annotated[int, Field(ge=1, le=32767)]] = Field(min_length=1, max_length=10)

    @field_validator("uf")
    @classmethod
    def upper_uf(cls, value: str) -> str:
        return value.upper()


class PlaceSportRead(BaseModel):
    id: int
    name: str


class PlaceRead(BaseModel):
    id: int
    name: str
    address: str
    city: str
    uf: str
    lat: float
    lng: float
    description: str | None
    status: str
    created_at: datetime
    sports: list[PlaceSportRead]
    submitted_by_name: str | None = None


class PlaceFilters(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sport_id: int | None = Field(default=None, ge=1)
    uf: Annotated[str | None, StringConstraints(strip_whitespace=True, min_length=2, max_length=2)] = None
    status: str = Field(default="aprovado", pattern="^(pendente|aprovado|recusado)$")
    limit: int = Field(default=200, ge=1, le=500)
    offset: int = Field(default=0, ge=0, le=100_000)


class PlaceAreaFilters(BaseModel):
    """Locais de uma região do mapa (caixa visível) e/ou perto de um ponto, com paginação."""

    model_config = ConfigDict(extra="forbid")

    south: float | None = Field(default=None, ge=-90, le=90)
    north: float | None = Field(default=None, ge=-90, le=90)
    west: float | None = Field(default=None, ge=-180, le=180)
    east: float | None = Field(default=None, ge=-180, le=180)
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)
    sport_id: int | None = Field(default=None, ge=1)
    limit: int = Field(default=10, ge=1, le=50)
    offset: int = Field(default=0, ge=0, le=100_000)


class PlaceMarker(BaseModel):
    id: int
    name: str
    lat: float
    lng: float


class PlaceNear(PlaceRead):
    distance_km: float | None = None


class PlacePage(BaseModel):
    items: list[PlaceNear]
    total: int
    limit: int
    offset: int


class PlaceAction(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["approve", "reject", "delete"]
