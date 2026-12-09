"""Tarefas de inicialização da API (rodam uma vez, quando o servidor sobe)."""
import logging
from datetime import UTC, datetime

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import AccountStatus, PermissionType, User
from app.schemas import UserCreate

# Mesmo logger do uvicorn: aparece junto com os logs do servidor.
logger = logging.getLogger("uvicorn.error")


def ensure_admin(db: Session, *, email: str, password: str, name: str) -> tuple[User, bool]:
    """Garante que existe uma conta com este e-mail. Devolve (usuário, foi_criado).

    - Só CRIA: se o e-mail já existir, não muda nada (nem senha, nem permissão).
      Assim, trocar ADMIN_PASSWORD depois não tem efeito, e uma conta comum
      cadastrada antes nunca é promovida por engano.
    - Os dados passam pelas mesmas regras do cadastro (UserCreate).
    """
    data = UserCreate(name=name, email=email, password=password)

    existing = db.scalar(select(User).where(User.email == data.email))
    if existing is not None:
        return existing, False

    admin = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        permission=PermissionType.ADMINISTRADOR,
        status=AccountStatus.ATIVADA,
        email_verified_at=datetime.now(UTC),  # conta criada pelo sistema: não há e-mail a confirmar
    )
    try:
        with db.begin_nested():
            db.add(admin)
            db.flush()
    except IntegrityError as exc:
        # duas instâncias subindo juntas: a outra criou primeiro
        if "uq_users_email" in str(exc.orig):
            winner = db.scalar(select(User).where(User.email == data.email))
            if winner is not None:
                return winner, False
        raise
    return admin, True


def create_initial_admin() -> None:
    """Cria o admin definido em ADMIN_EMAIL / ADMIN_PASSWORD / ADMIN_NAME, se ele não existir."""
    email, password = settings.admin_email, settings.admin_password
    if email is None and password is None:
        return
    if email is None or password is None:
        raise RuntimeError("Defina ADMIN_EMAIL e ADMIN_PASSWORD juntos (ou deixe os dois em branco).")

    with SessionLocal() as db:
        try:
            user, created = ensure_admin(db, email=email, password=password, name=settings.admin_name)
        except ValidationError as exc:
            # só os campos e mensagens: nunca o valor (a senha não pode ir para o log)
            problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
            raise RuntimeError(f"ADMIN_EMAIL/ADMIN_PASSWORD/ADMIN_NAME inválidos: {problems}") from None
        db.commit()
        is_admin = user.permission is PermissionType.ADMINISTRADOR
        user_email = user.email

    if created:
        logger.info("Admin inicial criado: %s", user_email)
    elif is_admin:
        logger.info("Admin inicial já existe: %s (nada a fazer)", user_email)
    else:
        logger.warning(
            "ADMIN_EMAIL (%s) já pertence a uma conta que NÃO é administradora; nada foi alterado.",
            user_email,
        )
