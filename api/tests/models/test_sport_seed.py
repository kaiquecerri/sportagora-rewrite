from sqlalchemy import select

from app.models import Sport


def test_sports_were_seeded_by_migration(db):
    names = set(db.scalars(select(Sport.name)).all())

    assert len(names) >= 10
    assert {"Futebol", "Futsal", "Vôlei", "Basquete"} <= names
