from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SavedSearchIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sport_id: int | None = Field(default=None, gt=0)
    uf: str | None = Field(default=None, min_length=2, max_length=2)
    city: str | None = Field(default=None, min_length=1, max_length=60)
    q: str | None = Field(default=None, min_length=1, max_length=100)

    @model_validator(mode="after")
    def at_least_one_filter(self) -> "SavedSearchIn":
        if self.sport_id is None and self.uf is None and self.city is None and self.q is None:
            raise ValueError("Escolha pelo menos um filtro (esporte, UF, cidade ou texto)")
        return self


class SavedSearchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sport_id: int | None
    uf: str | None
    city: str | None
    q: str | None
    created_at: datetime
