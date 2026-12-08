class AppError(Exception):
    """Base de todas as exceções."""

class InvalidTokenError(AppError):
    """Token ausente, mal informado, adulterado ou expirado."""

class EmailAlreadyRegisteredError(AppError):
    """Já existe uma conta com este e-mail."""

class InvalidCredentialsError(AppError):
    """E-mail ou senha incorretos, ou conta inativa."""
    