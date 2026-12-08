from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import InvalidTokenError
from app.core.security import decode_access_token
from app.db.session import get_db
from app.models import AccountStatus, PermissionType, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token")

DbSession = Annotated[Session, Depends(get_db)]

def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        user_id = decode_access_token(token)
    except InvalidTokenError:
        raise credentials_error

    user = db.get(User, user_id)
    if user is None or user.status is not AccountStatus.ATIVADA:
        raise credentials_error

    return user

CurrentUser = Annotated[User, Depends(get_current_user)]

def require_role(*roles: PermissionType):
    def checker(user: CurrentUser) -> User:
        if user.permission not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Sem permissão para esta ação",
            )
        return user
    return checker

# Dependências prontas, para usar em dependencies=[Depends(...)] (routers e decoradores)
require_organizer = require_role(PermissionType.ORGANIZADOR, PermissionType.ADMINISTRADOR)
require_admin = require_role(PermissionType.ADMINISTRADOR)

# Apelidos para usar nos parâmetros das rotas (quando a rota precisa do usuário)
CurrentOrganizer = Annotated[User, Depends(require_organizer)]
CurrentAdmin = Annotated[User, Depends(require_admin)]
