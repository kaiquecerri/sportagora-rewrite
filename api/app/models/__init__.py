# Importe aqui TODOS os modelos: o Alembic só enxerga as tabelas dos modelos importados.
from app.models.address import Address
from app.models.event import Event
from app.models.registration import Registration
from app.models.sport import Sport
from app.models.ticket import Ticket
from app.models.user import AccountStatus, PermissionType, User

__all__ = [
    "AccountStatus",
    "Address",
    "Event",
    "PermissionType",
    "Registration",
    "Sport",
    "Ticket",
    "User",
]
