import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.exceptions import InvalidTokenError
from app.core.security import decode_access_token_claims
from app.db.session import get_db
from app.models import AccountStatus, PermissionType, User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/token", auto_error=False)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

DbSession = Annotated[Session, Depends(get_db)]

def get_current_user(
    request: Request,
    bearer: Annotated[str | None, Depends(oauth2_scheme)],
    db: DbSession,
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Não foi possível validar as credenciais",
        headers={"WWW-Authenticate": "Bearer"},
    )

    token = bearer
    if token is None:
        # sessão do navegador: cookie httpOnly. Pedidos que alteram dados exigem o cabeçalho
        # X-CSRF-Token igual ao cookie sa_csrf (outro site não consegue ler o cookie para copiar).
        token = request.cookies.get("sa_access")
        if token and request.method not in SAFE_METHODS:
            sent, expected = request.headers.get("x-csrf-token", ""), request.cookies.get("sa_csrf", "")
            if not expected or not secrets.compare_digest(sent, expected):
                raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Requisição bloqueada (CSRF)")
    if not token:
        raise credentials_error
    try:
        user_id, issued_at = decode_access_token_claims(token)
    except InvalidTokenError:
        raise credentials_error

    user = db.get(User, user_id)
    if user is None or user.status is not AccountStatus.ATIVADA or user.email_verified_at is None:
        raise credentials_error
    # trocar/redefinir a senha derruba todas as sessões abertas antes disso
    if user.password_changed_at is not None and issued_at < int(user.password_changed_at.timestamp()):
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
