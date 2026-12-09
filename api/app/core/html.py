"""Sanitização do HTML da descrição de eventos.

A descrição é escrita por usuários e exibida como HTML no site (v-html), então NUNCA se
confia no que vem do cliente: o servidor reduz o HTML a uma lista curta de tags de formatação.
Scripts, estilos, eventos (onclick...), iframes, imagens e links `javascript:` são removidos.
"""
import nh3

ALLOWED_TAGS = {
    "p", "br", "b", "strong", "i", "em", "u", "s", "h2", "h3", "ul", "ol", "li",
    "blockquote", "a", "font",
}
ALLOWED_ATTRIBUTES = {"a": {"href"}, "font": {"size"}}
ALLOWED_SCHEMES = {"http", "https", "mailto"}


def sanitize_html(value: str) -> str:
    return nh3.clean(
        value,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes=ALLOWED_SCHEMES,
        link_rel="noopener noreferrer nofollow",
        strip_comments=True,
    ).strip()


def visible_text(html: str) -> str:
    """Só o texto (sem tags), para validar que a descrição não é vazia."""
    return nh3.clean(html, tags=set()).replace("&nbsp;", " ").strip()
