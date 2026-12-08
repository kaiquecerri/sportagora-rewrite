from fastapi import FastAPI
from app.api.routes import auth, users

app = FastAPI(title="SportAgora", version="0.1.0")

app.include_router(auth.router)
app.include_router(users.router)

@app.get("/health")
def health():
    return {"status":"ok"}