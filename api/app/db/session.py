from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

# Pool explícito: cada worker abre no máximo 20 conexões e, se faltar conexão, falha em 10 s
# (em vez de deixar a requisição pendurada por 30 s, o padrão). pre_ping descarta conexões mortas.
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=10,
    pool_timeout=10,
    pool_recycle=1800,
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

def get_db() -> Generator[Session]:
    with SessionLocal() as db:
        yield db