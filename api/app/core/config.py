from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # Uploads de imagens (fotos e banners). Em produção é um volume do Docker.
    upload_dir: str = "uploads"
    max_upload_mb: int = 5

    # Admin inicial: criado na subida da API se ainda não existir (veja services/bootstrap.py).
    # Deixe em branco para não criar nenhum.
    admin_email: str | None = None
    admin_password: str | None = None
    admin_name: str = "Administrador"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("admin_email", "admin_password", mode="before")
    @classmethod
    def blank_means_unset(cls, value):
        # "ADMIN_EMAIL=" no .env chega como string vazia: trata como "não definido"
        if isinstance(value, str) and not value.strip():
            return None
        return value


settings = Settings()
