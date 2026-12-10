from datetime import datetime

from pydantic import BaseModel


class WaitlistRead(BaseModel):
    ticket_id: int
    ticket_name: str
    event_id: int
    event_title: str
    event_starts_at: datetime
    position: int
    # preenchidos só quando a vaga foi oferecida (ingresso grátis) e aguarda confirmação
    offered: bool = False
    claim_deadline: datetime | None = None
