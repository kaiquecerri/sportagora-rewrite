from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.core.security import hash_password, verify_password
from app.models import User
from app.schemas import UserUpdate


def update_profile(db: Session, user: User, data: UserUpdate) -> User:
    """Altera nome, e-mail e data de nascimento (null no corpo = não alterar)."""
    changes = {k: v for k, v in data.model_dump(exclude_unset=True).items() if v is not None}
    try:
        with db.begin_nested():  # savepoint: o e-mail único é garantido pelo banco, sem corrida
            for field, value in changes.items():
                setattr(user, field, value)
            db.flush()
    except IntegrityError as exc:
        if "uq_users_email" in str(exc.orig):
            raise EmailAlreadyRegisteredError("E-mail já cadastrado") from exc
        raise
    return user


def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not verify_password(current_password, user.password_hash):
        raise InvalidCredentialsError("Senha atual incorreta")
    user.password_hash = hash_password(new_password)
    db.flush()
