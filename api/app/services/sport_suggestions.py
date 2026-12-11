"""Sugestões de esporte: qualquer usuário sugere, o administrador aprova (vira esporte) ou recusa."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ExtraNotFoundError, SportNameTakenError
from app.models import Sport, SportSuggestion, User
from app.schemas.admin import SportSuggestionRead
from app.services import admin as admin_service
from app.services import notifications

MAX_PENDING_PER_USER = 5


def suggest(db: Session, user: User, name: str) -> SportSuggestion:
    name = " ".join(name.split())
    if db.scalar(select(func.count()).select_from(Sport).where(func.lower(Sport.name) == name.lower())):
        raise SportNameTakenError("Esse esporte já existe: escolha-o na lista")
    pending = db.scalar(
        select(func.count()).select_from(SportSuggestion).where(SportSuggestion.user_id == user.id, SportSuggestion.status == "pendente")
    )
    if pending >= MAX_PENDING_PER_USER:
        raise SportNameTakenError("Você já tem sugestões demais esperando análise")
    suggestion = SportSuggestion(user_id=user.id, name=name)
    db.add(suggestion)
    db.flush()
    return suggestion


def list_pending(db: Session, limit: int, offset: int) -> tuple[list[SportSuggestionRead], int]:
    where = SportSuggestion.status == "pendente"
    total = db.scalar(select(func.count()).select_from(SportSuggestion).where(where)) or 0
    rows = db.execute(
        select(SportSuggestion, User.name).join(User, User.id == SportSuggestion.user_id).where(where)
        .order_by(SportSuggestion.id).limit(limit).offset(offset)
    ).all()
    return [
        SportSuggestionRead(id=s.id, name=s.name, status=s.status, user_name=n, created_at=s.created_at) for s, n in rows
    ], total


def decide(db: Session, suggestion_id: int, action: str) -> SportSuggestion:
    s = db.get(SportSuggestion, suggestion_id)
    if s is None or s.status != "pendente":
        raise ExtraNotFoundError("Sugestão não encontrada")
    if action == "approve":
        try:
            admin_service.create_sport(db, s.name)
        except SportNameTakenError:
            pass  # já foi criado por outro caminho: a sugestão cumpriu o papel
        s.status = "aprovada"
        notifications.notify(db, s.user_id, "Esporte aprovado", f'"{s.name}" já está disponível para criar eventos.', "/")
    else:
        s.status = "recusada"
        notifications.notify(db, s.user_id, "Sugestão de esporte", f'Não conseguimos adicionar "{s.name}" por enquanto.', None, email=False)
    db.flush()
    return s
