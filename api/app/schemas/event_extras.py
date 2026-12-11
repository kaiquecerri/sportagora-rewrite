from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class SponsorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str | None
    logo: str


class ResultItemIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=80)
    detail: str | None = Field(default=None, max_length=80)


class ResultsIn(BaseModel):
    """Lista na ordem de chegada: a posição é a ordem na lista."""

    model_config = ConfigDict(extra="forbid")

    items: list[ResultItemIn] = Field(max_length=500)


class ResultRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    position: int
    name: str
    detail: str | None


class PhotoRead(BaseModel):
    id: int
    user_id: int
    path: str
    created_at: datetime
    status: str = "aprovada"
    flagged: bool = False


class PhotoModeration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    action: Literal["approve", "reject"]


def clean_url(value: str | None) -> str | None:
    """Só aceita http(s): bloqueia javascript: e afins num link que outras pessoas vão clicar."""
    if value is None or not value.strip():
        return None
    value = value.strip()
    if len(value) > 300 or not value.lower().startswith(("http://", "https://")):
        raise ValueError("O link do patrocinador deve começar com http:// ou https://")
    return value





class PhotoPage(BaseModel):
    items: list[PhotoRead]
    total: int
    limit: int
    offset: int
