from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class QuestionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=3, max_length=300)


class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str = Field(min_length=1, max_length=1000)


class QuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    asker_name: str
    question: str
    answer: str | None
    answered_at: datetime | None
    created_at: datetime
