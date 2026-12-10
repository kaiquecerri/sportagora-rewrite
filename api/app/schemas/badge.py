from pydantic import BaseModel


class BadgeRead(BaseModel):
    threshold: int
    name: str
    icon: str
    unlocked: bool
