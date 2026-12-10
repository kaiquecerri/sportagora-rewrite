import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.api.errors import too_many_response
from app.api.routes import (
    admin,
    auth,
    coupons,
    events,
    notifications,
    payments,
    places,
    plans,
    registrations,
    reports,
    reviews,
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
from app.services.bootstrap import create_initial_admin
from app.services.images import PUBLIC_PREFIX, upload_root


async def _notification_worker() -> None:
    """Envia e-mails pendentes e lembretes de tempos em tempos (sem fila externa)."""
    while True:
        await asyncio.to_thread(notifications_service.tick, SessionLocal)
        await asyncio.sleep(settings.notification_interval_seconds)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Roda uma vez quando o servidor sobe (as migrations já foram aplicadas antes).
    create_initial_admin()
    with SessionLocal() as db:  # limpeza de contadores e tokens vencidos
        throttle.purge_expired(db)
        auth_service.purge_old_tokens(db)
        payments_service.release_expired(db)
        notifications_service.purge_old(db)
        db.commit()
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
app.include_router(reviews.router)
app.include_router(coupons.router)
app.include_router(tickets.router)
app.include_router(registrations.router)
app.include_router(payments.router)
app.include_router(plans.router)
app.include_router(places.router)
app.include_router(notifications.router)
app.include_router(reports.router)

# Imagens enviadas. Em produção o Caddy serve /uploads direto do volume; isto atende o dev.
upload_root().mkdir(parents=True, exist_ok=True)
app.mount(PUBLIC_PREFIX, StaticFiles(directory=upload_root()), name="uploads")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/health/ready")
def ready(response: Response):
    """Pronto para atender: confere que o banco responde (use este no monitor de disponibilidade)."""
    try:
        with SessionLocal() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError:
        response.status_code = 503
        return {"status": "db-indisponivel"}
    return {"status": "ok"}
