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
