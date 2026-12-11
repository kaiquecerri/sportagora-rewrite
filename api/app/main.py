import asyncio
from contextlib import asynccontextmanager
from datetime import UTC, datetime

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.exc import TimeoutError as PoolTimeoutError

from app.api.errors import too_many_response
from app.api.routes import (
    admin,
    auth,
    badges,
    coupons,
    event_extras,
    event_questions,
    events,
    follows,
    notifications,
    payments,
    places,
    plans,
    push,
    referrals,
    registrations,
    reports,
    reviews,
    saved_searches,
    seo,
    sports,
    tickets,
    users,
)
from app.core.config import settings
from app.core.exceptions import InvalidLinkError, TooManyAttemptsError
from app.db.session import SessionLocal
from app.services import auth as auth_service
from app.services import notifications as notifications_service
from app.services import payments as payments_service
from app.services import throttle
from app.services import waitlist as waitlist_service
from app.services.bootstrap import create_initial_admin
from app.services.images import PUBLIC_PREFIX, upload_root


def _release_expired_waitlist_offers() -> None:
    with SessionLocal() as db:
        waitlist_service.release_expired_offers(db)
        db.commit()


async def _notification_worker() -> None:
    """Envia e-mails pendentes e lembretes de tempos em tempos (sem fila externa)."""
    while True:
        await asyncio.to_thread(notifications_service.tick, SessionLocal)
        await asyncio.to_thread(_release_expired_waitlist_offers)
        await asyncio.sleep(settings.notification_interval_seconds)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Roda uma vez quando o servidor sobe (as migrations já foram aplicadas antes).
    create_initial_admin()
    with SessionLocal() as db:  # limpeza de contadores e tokens vencidos
        throttle.purge_expired(db)
        auth_service.purge_old_tokens(db)
        payments_service.release_expired(db)
        waitlist_service.release_expired_offers(db)
        notifications_service.purge_old(db)
        db.commit()
    app.state.worker_started_at = datetime.now(UTC)
    worker = asyncio.create_task(_notification_worker()) if settings.notification_interval_seconds > 0 else None
    yield
    if worker:
        worker.cancel()


if settings.sentry_dsn:  # erros inesperados chegam ao Sentry; sem dados pessoais (e-mail, IP, cabeçalhos)
    import sentry_sdk

    sentry_sdk.init(dsn=settings.sentry_dsn, send_default_pii=False, traces_sample_rate=0.0)

app = FastAPI(title="SportAgora", version="0.1.0", lifespan=lifespan)

@app.exception_handler(TooManyAttemptsError)
def too_many_attempts(_: Request, exc: TooManyAttemptsError):
    return too_many_response(exc.retry_after)


@app.exception_handler(PoolTimeoutError)
def pool_exhausted(_: Request, __: PoolTimeoutError):
    # Todas as conexões do banco estão ocupadas (pico de acessos): resposta rápida e limpa em vez
    # de deixar a exceção subir como um 500 cru. O cliente pode tentar de novo em instantes.
    return JSONResponse(
        status_code=503,
        content={"detail": "Serviço ocupado no momento. Tente novamente em instantes."},
        headers={"Retry-After": "2"},
    )


@app.exception_handler(InvalidLinkError)
def invalid_link(_: Request, exc: InvalidLinkError):
    return JSONResponse(status_code=400, content={"detail": "Link inválido ou expirado. Peça um novo."})


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    # respostas de autenticação e de dados da conta nunca devem ficar em cache (nem do navegador nem de proxy)
    if request.url.path.startswith(("/auth", "/users")):
        response.headers["Cache-Control"] = "no-store"
    return response


app.include_router(seo.router)
app.include_router(auth.router)
app.include_router(admin.router)
app.include_router(users.router)
app.include_router(sports.router)
app.include_router(events.router)
app.include_router(events.favorites_router)
app.include_router(follows.router)
app.include_router(event_questions.router)
app.include_router(badges.router)
app.include_router(event_extras.router)
app.include_router(reviews.router)
app.include_router(coupons.router)
app.include_router(tickets.router)
app.include_router(registrations.router)
app.include_router(payments.router)
app.include_router(plans.router)
app.include_router(places.router)
app.include_router(places.photos_router)
app.include_router(push.router)
app.include_router(notifications.router)
app.include_router(saved_searches.router)
app.include_router(referrals.router)
app.include_router(reports.router)

# Imagens enviadas. Em produção o Caddy serve /uploads direto do volume; isto atende o dev.
upload_root().mkdir(parents=True, exist_ok=True)
app.mount(PUBLIC_PREFIX, StaticFiles(directory=upload_root()), name="uploads")


@app.get("/health")
def health():
    return {"status": "ok"}


def _worker_status(response: Response) -> str:
    """Rotina de e-mails/lembretes: 'desligado' (intervalo 0), 'ok' ou 'parado' (sem rodada completa há muito tempo)."""
    interval = settings.notification_interval_seconds
    if interval <= 0:
        return "desligado"
    last = notifications_service.last_tick_at
    limit = max(5 * interval, 300)
    started = getattr(app.state, "worker_started_at", None)
    reference = last or started
    if reference is not None and (datetime.now(UTC) - reference).total_seconds() > limit:
        response.status_code = 503
        return "parado"
    return "ok"


@app.get("/health/ready")
def ready(response: Response):
    """Pronto para atender: confere que o banco responde (use este no monitor de disponibilidade)."""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = 503
        return {"status": "db-indisponivel"}
    return {"status": "ok", "worker": _worker_status(response)}
