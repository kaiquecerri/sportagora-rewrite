from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes import auth, events, registrations, sports, tickets, users
from app.services.bootstrap import create_initial_admin


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Roda uma vez quando o servidor sobe (as migrations já foram aplicadas antes).
    create_initial_admin()
    yield


app = FastAPI(title="SportAgora", version="0.1.0", lifespan=lifespan)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(sports.router)
app.include_router(events.router)
app.include_router(tickets.router)
app.include_router(registrations.router)


@app.get("/health")
def health():
    return {"status": "ok"}
