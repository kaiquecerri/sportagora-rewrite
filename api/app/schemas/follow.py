from pydantic import BaseModel


class OrganizerRead(BaseModel):
    id: int
    name: str
    following: bool = False
