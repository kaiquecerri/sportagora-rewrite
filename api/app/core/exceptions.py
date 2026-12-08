class AppError(Exception):
    """Base de todas as exceções."""

class InvalidTokenError(AppError):
    """Token ausente, mal informado, adulterado ou expirado."""