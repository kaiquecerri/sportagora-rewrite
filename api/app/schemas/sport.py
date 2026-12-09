from pydantic import BaseModel, ConfigDict


class SportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    icon: str | None
    banner: str | None
