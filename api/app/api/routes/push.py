from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.config import settings
from app.schemas.push import PushConfig, PushSubscribe, PushUnsubscribe
from app.services import push as push_service

router = APIRouter(prefix="/push", tags=["push"])


@router.get("/config", response_model=PushConfig)
def push_config():
    """Chave pública para o navegador se inscrever. 404 quando o push está desligado."""
    if not push_service.enabled():
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Notificações push indisponíveis")
    return PushConfig(public_key=settings.vapid_public_key)


@router.post("/subscribe", status_code=status.HTTP_204_NO_CONTENT)
def subscribe(data: PushSubscribe, user: CurrentUser, db: DbSession):
    push_service.subscribe(db, user.id, data.endpoint, data.keys.p256dh, data.keys.auth)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/unsubscribe", status_code=status.HTTP_204_NO_CONTENT)
def unsubscribe(data: PushUnsubscribe, user: CurrentUser, db: DbSession):
    push_service.unsubscribe(db, user.id, data.endpoint)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
