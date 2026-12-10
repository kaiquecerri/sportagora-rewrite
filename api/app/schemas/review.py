from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReviewIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=500)

    @field_validator("comment")
    @classmethod
    def clean(cls, value: str | None) -> str | None:
        value = (value or "").strip()
        return value or None


class ReviewRead(BaseModel):
    rating: int
    comment: str | None
    author: str
    created_at: datetime


class ReviewSummary(BaseModel):
    average: float | None
    count: int
    items: list[ReviewRead]


class MyReview(BaseModel):
    can_review: bool
    rating: int | None = None
    comment: str | None = None
