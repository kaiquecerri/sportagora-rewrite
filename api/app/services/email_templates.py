"""Textos dos e-mails. Os valores inseridos no HTML passam por escape."""
from html import escape

from app.services.mailer import Mail

BRAND = "#D72638"


def _layout(title: str, paragraphs: list[str], button: tuple[str, str] | None, footer: str) -> tuple[str, str]:
    body = "".join(f'<p style="margin:0 0 16px;line-height:1.5">{escape(p)}</p>' for p in paragraphs)
    btn = ""
    plain = "\n\n".join(paragraphs)
    if button:
        label, url = button
        btn = (
            f'<p style="margin:24px 0"><a href="{escape(url, quote=True)}" style="background:{BRAND};color:#fff;'
            f'text-decoration:none;padding:12px 24px;border-radius:999px;font-weight:700;display:inline-block">'
            f"{escape(label)}</a></p>"
            f'<p style="font-size:12px;color:#64748b;word-break:break-all">Se o botão não funcionar, copie este '
            f"endereço no navegador:<br>{escape(url)}</p>"
        )
        plain += f"\n\n{label}: {url}"
    html = (
        '<div style="font-family:Arial,sans-serif;max-width:520px;margin:0 auto;padding:24px;color:#0f172a">'
        f'<h1 style="color:{BRAND};font-size:22px;margin:0 0 20px">Sport Agora</h1>'
        f'<h2 style="font-size:18px;margin:0 0 16px">{escape(title)}</h2>{body}{btn}'
        f'<hr style="border:none;border-top:1px solid #e2e8f0;margin:24px 0">'
        f'<p style="font-size:12px;color:#64748b">{escape(footer)}</p></div>'
    )
    return plain + f"\n\n--\n{footer}", html


def _mail(to: str, subject: str, paragraphs: list[str], button: tuple[str, str] | None, footer: str) -> Mail:
    text, html = _layout(subject, paragraphs, button, footer)
    return Mail(to=to, subject=subject, text=text, html=html)


IGNORE = "Se você não fez essa solicitação, pode ignorar este e-mail: nada será alterado."


def verify_email(to: str, name: str, url: str, hours: int) -> Mail:
    return _mail(to, "Confirme seu e-mail", [
        f"Olá, {name}! Falta só um passo para ativar sua conta.",
        f"Clique no botão abaixo para confirmar seu e-mail. O link vale por {hours} horas e só pode ser usado uma vez.",
    ], ("Confirmar e-mail", url), IGNORE)


def already_registered(to: str, name: str, reset_url: str) -> Mail:
    return _mail(to, "Você já tem uma conta no Sport Agora", [
        f"Olá, {name}! Alguém tentou criar uma conta com este e-mail, mas ele já está cadastrado.",
        "Se foi você e esqueceu a senha, é possível criar uma nova pelo botão abaixo.",
    ], ("Redefinir senha", reset_url), IGNORE)


def reset_password(to: str, name: str, url: str, minutes: int) -> Mail:
    return _mail(to, "Redefinição de senha", [
        f"Olá, {name}! Recebemos um pedido para redefinir a senha da sua conta.",
        f"O link vale por {minutes} minutos e só pode ser usado uma vez.",
    ], ("Criar nova senha", url), IGNORE)


def password_changed(to: str, name: str) -> Mail:
    return _mail(to, "Sua senha foi alterada", [
        f"Olá, {name}! A senha da sua conta foi alterada e as sessões abertas foram encerradas.",
        "Se não foi você, redefina a senha agora pela opção 'Esqueci minha senha' e fale com a gente.",
    ], None, "Este é um aviso automático de segurança.")


def confirm_new_email(to: str, name: str, url: str, minutes: int) -> Mail:
    return _mail(to, "Confirme seu novo e-mail", [
        f"Olá, {name}! Pediram para usar este endereço como e-mail da sua conta no Sport Agora.",
        f"Confirme pelo botão abaixo (o link vale por {minutes} minutos).",
    ], ("Confirmar novo e-mail", url), IGNORE)


def email_change_requested(to: str, name: str, new_email: str) -> Mail:
    return _mail(to, "Pedido para trocar o e-mail da conta", [
        f"Olá, {name}! Foi pedido para trocar o e-mail da sua conta para {new_email}.",
        "A troca só acontece depois que o novo endereço for confirmado. Se não foi você, troque sua senha.",
    ], None, "Este é um aviso automático de segurança.")


def email_changed(to: str, name: str, new_email: str) -> Mail:
    return _mail(to, "O e-mail da sua conta foi alterado", [
        f"Olá, {name}! O e-mail da sua conta agora é {new_email}.",
        "Se não foi você, entre em contato imediatamente.",
    ], None, "Este é um aviso automático de segurança.")


def account_locked(to: str, name: str, minutes: int) -> Mail:
    return _mail(to, "Tentativas de acesso bloqueadas", [
        (
            f"Olá, {name}! Houve várias tentativas de entrar na sua conta com a senha errada, "
            f"então o acesso foi bloqueado por {minutes} minutos."
        ),
        "Se foi você, aguarde ou use 'Esqueci minha senha'. Se não foi, recomendamos trocar a senha.",
    ], None, "Este é um aviso automático de segurança.")


def notification(to: str, name: str, title: str, body: str, url: str | None) -> Mail:
    return _mail(to, title, [f"Olá, {name}!", body], ("Abrir no Sport Agora", url) if url else None,
                 "Você recebe este e-mail por causa da sua atividade no Sport Agora.")
