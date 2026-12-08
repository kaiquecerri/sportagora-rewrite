from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import EmailAlreadyRegisteredError, InvalidCredentialsError
from app.core.security import hash_password, verify_password
from app.models import AccountStatus, User
from app.schemas import UserCreate

# Hash válido usado só para gastar o mesmo tempo quando o e-mail não existe.
DUMMY_PASSWORD_HASH = hash_password("senha-falsa-so-para-igualar-o-tempo")

def register_user(db: Session, data: UserCreate) -> User:
    user_exists = db.scalar(select(User).where(User.email == data.email))
    if user_exists is not None:
        raise EmailAlreadyRegisteredError("E-mail já cadastrado")

    user = User(
        name=data.name,
        email=data.email,
        password_hash=hash_password(data.password),
        birth_date=data.birth_date,
        status=AccountStatus.ATIVADA
    )

    try:
        with db.begin_nested():
            db.add(user)
            db.flush()
    except IntegrityError as exc:
        if "uq_users_email" in str(exc.orig):
            raise EmailAlreadyRegisteredError("E-mail já cadastrado") from exc
        raise

    return user

def authenticate(db: Session, email: str, password: str) -> User:
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        #EVITAR DE DESCOBRIR QUE A CONTA NÃO EXISTE PELO TEMPO DE RESPOSTA
        verify_password(password, DUMMY_PASSWORD_HASH)
        raise InvalidCredentialsError("E-mail ou senha incorretos")
    
    password_is_correct = verify_password(password, user.password_hash)

    if not password_is_correct:
        raise InvalidCredentialsError("E-mail ou senha incorretos")

    if user.status is not AccountStatus.ATIVADA:
        raise InvalidCredentialsError("E-mail ou senha incorretos")

    return user

    