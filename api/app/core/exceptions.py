class AppError(Exception):
    """Base de todas as exceções."""

class InvalidTokenError(AppError):
    """Token ausente, mal informado, adulterado ou expirado."""

class EmailAlreadyRegisteredError(AppError):
    """Já existe uma conta com este e-mail."""

class InvalidCredentialsError(AppError):
    """E-mail ou senha incorretos, ou conta inativa."""


class SportNotFoundError(AppError):
    """O esporte informado não existe."""


class EventNotFoundError(AppError):
    """Evento inexistente ou desativado."""


class NotEventOwnerError(AppError):
    """O usuário não é o dono do evento nem administrador."""


class EventAlreadyStartedError(AppError):
    """O evento já começou e não pode mais ser editado."""


class InvalidEventDatesError(AppError):
    """Datas do evento inconsistentes (fim antes do início)."""


class TicketNotFoundError(AppError):
    """Ingresso inexistente (ou de evento desativado)."""


class EventClosedError(AppError):
    """O evento já terminou: não aceita novos ingressos nem inscrições."""


class SoldOutError(AppError):
    """Ingressos esgotados."""


class InvalidTicketQuantityError(AppError):
    """A nova quantidade é menor que a já vendida."""


class RegistrationNotFoundError(AppError):
    """Inscrição inexistente (ou de outra pessoa)."""


class RegistrationNotCancellableError(AppError):
    """Inscrição já usada, paga ou de evento que já começou."""


class InvalidImageError(AppError):
    """O arquivo enviado não é uma imagem JPEG, PNG ou WebP válida."""


class ImageTooLargeError(AppError):
    """A imagem passa do tamanho máximo permitido."""
