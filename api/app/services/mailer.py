"""Envio de e-mail. O backend vem de MAIL_BACKEND: smtp (produção/Mailpit), console (log) ou memory (testes)."""
import logging
import smtplib
import socket
import ssl
from dataclasses import dataclass
from email.message import EmailMessage
from email.utils import formataddr, parseaddr

from app.core.config import settings

logger = logging.getLogger("uvicorn.error")


@dataclass
class Mail:
    to: str
    subject: str
    text: str
    html: str


# Só usado quando MAIL_BACKEND=memory (testes): tudo o que "foi enviado".
outbox: list[Mail] = []


def send_email(mail: Mail) -> bool:
    """Envia sem nunca levantar erro: falha de e-mail não pode derrubar a requisição nem vazar no resultado.

    Devolve False quando o envio falhou (a caixa de saída usa isso para tentar de novo mais tarde)."""
    try:
        if settings.mail_backend == "memory":
            outbox.append(mail)
        elif settings.mail_backend == "smtp":
            _send_smtp(mail)
        else:
            # destinatário e assunto bastam; o corpo tem links com token e não deve ir para o log
            logger.info("E-mail (console) para %s: %s", mail.to, mail.subject)
        return True
    except Exception:
        logger.exception("Falha ao enviar e-mail para %s", mail.to)
        return False


class _IPv4SMTP(smtplib.SMTP):
    """SMTP que só conecta por IPv4: o Docker na EC2 não tem rota IPv6 e o Gmail anuncia endereços IPv6."""

    def _get_socket(self, host, port, timeout):
        ip = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_STREAM)[0][4][0]
        return socket.create_connection((ip, port), timeout, self.source_address)


def _send_smtp(mail: Mail) -> None:
    msg = EmailMessage()
    name, address = parseaddr(settings.mail_from)
    msg["From"] = formataddr((name, address))
    msg["To"] = mail.to
    msg["Subject"] = mail.subject
    msg.set_content(mail.text)
    msg.add_alternative(mail.html, subtype="html")
    with _IPv4SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        if settings.smtp_starttls:
            smtp.starttls(context=ssl.create_default_context())  # valida o certificado do servidor
        if settings.smtp_user and settings.smtp_password:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)
