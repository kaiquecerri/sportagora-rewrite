from decimal import Decimal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str
    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 30
    # Cookies da sessão. "Secure" liga sozinho quando o site é https. O refresh só viaja para
    # {prefixo}/auth (o Caddy expõe a API em /api; nos testes o prefixo é vazio).
    cookie_api_prefix: str = "/api"

    # Uploads de imagens (fotos e banners). Em produção é um volume do Docker.
    upload_dir: str = "uploads"
    max_upload_mb: int = 5

    # Admin inicial: criado na subida da API se ainda não existir (veja services/bootstrap.py).
    # Deixe em branco para não criar nenhum.
    admin_email: str | None = None
    admin_password: str | None = None
    admin_name: str = "Administrador"

    # Segurança do login. 5 erros seguidos bloqueiam o e-mail por 15 min; o IP tem um limite maior
    # (vários usuários podem dividir o mesmo IP).
    login_max_attempts: int = 5
    login_ip_max_attempts: int = 20
    login_block_minutes: int = 15

    # IPs que não sofrem limite de tentativas (separados por vírgula). TEMPORÁRIO, para testes:
    # quem usa um IP daqui nunca é bloqueado, então deixe vazio em produção de verdade.
    throttle_exempt_ips: str = ""

    # Pagamentos: "fake" (desenvolvimento/testes, aprovação simulada) ou "mercadopago"
    payment_provider: str = "fake"
    mp_access_token: str = ""  # credencial TEST-... para testes, APP_USR-... em produção
    payment_webhook_token: str = "troque-este-token"  # segredo na URL do webhook
    # repasse aos organizadores: comissão da plataforma (%) e taxa do Mercado Pago (%) descontadas do que o evento
    # arrecadou (0 = a plataforma absorve), e quantos dias depois do fim do evento o saldo é liberado (prazo de estornos)
    platform_fee_percent: Decimal = Decimal(0)
    mp_fee_percent: Decimal = Decimal(0)
    payout_hold_days: int = 7
    payment_hold_minutes: int = 30  # quanto tempo o ingresso fica reservado aguardando o pagamento
    refund_deadline_hours: int = 24  # o participante pode cancelar e ser estornado até X h antes
    # Ingresso GRÁTIS: quando abre vaga na fila, a pessoa tem esse tempo para confirmar que ainda
    # quer ir antes da vaga passar para o próximo da fila (ingresso pago já tem um prazo parecido:
    # o tempo para pagar, settings.payment_hold_minutes).
    waitlist_claim_minutes: int = 60

    # Segundo plano: avisos por e-mail e lembretes (0 desliga, usado nos testes)
    notification_interval_seconds: int = 60
    reminder_hours: int = 24

    # Monitoramento de erros (Sentry): vazio = desligado
    sentry_dsn: str = ""

    # Versão vigente dos Termos de uso e da Política de privacidade (mude ao alterar os textos)
    terms_version: str = "2026-12"

    # Links enviados por e-mail (validade em minutos)
    verify_token_minutes: int = 60 * 24
    reset_token_minutes: int = 60
    email_change_token_minutes: int = 60

    # E-mail. "smtp" envia de verdade; "console" só escreve no log (dev sem servidor de e-mail);
    # "memory" guarda em uma lista (testes).
    mail_backend: str = "console"
    mail_from: str = "Sport Agora <nao-responda@sportagora.local>"
    smtp_host: str = "localhost"
    smtp_port: int = 587
    smtp_user: str | None = None
    smtp_password: str | None = None
    smtp_starttls: bool = True
    # Endereço público do site: os links dos e-mails apontam para ele.
    frontend_url: str = "http://localhost:5173"
    # Web push (VAPID). Vazio = push desligado. Gere o par com: python scripts/gen_vapid.py
    vapid_public_key: str = ""
    vapid_private_key: str = ""
    vapid_subject: str = "mailto:contato@sportagora.com.br"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @field_validator("admin_email", "admin_password", "smtp_user", "smtp_password", mode="before")
    @classmethod
    def blank_means_unset(cls, value):
        # "ADMIN_EMAIL=" no .env chega como string vazia: trata como "não definido"
        if isinstance(value, str) and not value.strip():
            return None
        return value


    @property
    def cookie_secure(self) -> bool:
        return self.frontend_url.startswith("https://")


settings = Settings()
