FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Usuário sem privilégios: se alguém invadir a API, não é root no container.
RUN useradd --create-home --uid 1000 app

# Pasta das imagens enviadas. Em produção é um volume; como a pasta já nasce com o dono
# certo, o volume novo herda a permissão (senão a API, que não é root, não conseguiria gravar).
RUN mkdir -p /app/uploads && chown app:app /app/uploads

# Dependências primeiro: esta camada só é refeita quando o requirements.txt muda.
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY --chown=app:app alembic.ini ./
COPY --chown=app:app alembic ./alembic
COPY --chown=app:app app ./app
# scripts de apoio (ex.: dados falsos para testes: python -m scripts.seed_load --n=20000)
COPY --chown=app:app scripts ./scripts

USER app
EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=20s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

# Aplica as migrations pendentes e sobe a API (exec: o uvicorn vira o PID 1 e recebe os sinais).
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
