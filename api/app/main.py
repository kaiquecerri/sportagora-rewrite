from fastapi import FastAPI

from app.api.routes import auth, events, registrations, sports, tickets, users

app = FastAPI(title="SportAgora", version="0.1.0")

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(sports.router)
app.include_router(events.router)
app.include_router(tickets.router)
app.include_router(registrations.router)


@app.get("/health")
def health():
    return {"status": "ok"}
