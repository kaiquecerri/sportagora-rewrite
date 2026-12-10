"""Pratique: locais esportivos (mapa)."""
import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import PlaceNotFoundError, SportNotFoundError
from app.models import PermissionType, Place, PlaceSport, Sport, User
from app.models.place import APPROVED, PENDING, REJECTED
from app.schemas.place import (
    PlaceAreaFilters,
    PlaceCreate,
    PlaceFilters,
    PlaceMarker,
    PlaceNear,
    PlacePage,
    PlaceRead,
    PlaceSportRead,
)


def _read(db: Session, places: list[Place]) -> list[PlaceRead]:
    ids = [p.id for p in places]
    sports: dict[int, list[PlaceSportRead]] = {i: [] for i in ids}
    if ids:
        rows = db.execute(
            select(PlaceSport.place_id, Sport.id, Sport.name)
            .join(Sport, PlaceSport.sport_id == Sport.id)
            .where(PlaceSport.place_id.in_(ids))
            .order_by(Sport.name)
        ).all()
        for place_id, sport_id, name in rows:
            sports[place_id].append(PlaceSportRead(id=sport_id, name=name))
    names = {}
    submitters = {p.submitted_by for p in places if p.submitted_by}
    if submitters:
        names = dict(db.execute(select(User.id, User.name).where(User.id.in_(submitters))).all())
    return [
        PlaceRead(
            id=p.id, name=p.name, address=p.address, city=p.city, uf=p.uf, lat=p.lat, lng=p.lng,
            description=p.description, status=p.status, created_at=p.created_at,
            sports=sports[p.id], submitted_by_name=names.get(p.submitted_by),
        )
        for p in places
    ]


def list_places(db: Session, f: PlaceFilters) -> list[PlaceRead]:
    query = select(Place).where(Place.status == f.status)
    if f.uf:
        query = query.where(Place.uf == f.uf.upper())
    if f.sport_id:
        query = query.join(PlaceSport, PlaceSport.place_id == Place.id).where(PlaceSport.sport_id == f.sport_id)
    places = list(db.scalars(query.order_by(Place.name).limit(f.limit).offset(f.offset)))
    return _read(db, places)


def _area_query(f: PlaceAreaFilters):
    query = select(Place).where(Place.status == APPROVED)
    if None not in (f.south, f.north):
        query = query.where(Place.lat.between(f.south, f.north))
    if None not in (f.west, f.east):
        query = query.where(Place.lng.between(f.west, f.east))
    if f.sport_id:
        query = query.where(Place.id.in_(select(PlaceSport.place_id).where(PlaceSport.sport_id == f.sport_id)))
    return query


def _km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = math.radians
    h = math.sin(r(lat2 - lat1) / 2) ** 2 + math.cos(r(lat1)) * math.cos(r(lat2)) * math.sin(r(lng2 - lng1) / 2) ** 2
    return 12742 * math.asin(math.sqrt(h))


def map_markers(db: Session, f: PlaceAreaFilters, limit: int = 400) -> list[PlaceMarker]:
    """Só o necessário para desenhar os pinos da região visível (id, nome e posição)."""
    rows = db.execute(_area_query(f).with_only_columns(Place.id, Place.name, Place.lat, Place.lng).limit(limit)).all()
    return [PlaceMarker(id=r.id, name=r.name, lat=r.lat, lng=r.lng) for r in rows]


def search(db: Session, f: PlaceAreaFilters) -> PlacePage:
    """Lista paginada da região; com `lat`/`lng` vem ordenada do mais perto para o mais longe."""
    query = _area_query(f)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    if f.lat is not None and f.lng is not None:
        # distância aproximada (plana) só para ordenar; os km exibidos são calculados com precisão
        dx = (Place.lng - f.lng) * math.cos(math.radians(f.lat))
        query = query.order_by((Place.lat - f.lat) * (Place.lat - f.lat) + dx * dx, Place.id)
    else:
        query = query.order_by(Place.name, Place.id)
    places = list(db.scalars(query.limit(f.limit).offset(f.offset)))
    items = []
    for read, place in zip(_read(db, places), places, strict=True):
        dist = _km(f.lat, f.lng, place.lat, place.lng) if f.lat is not None and f.lng is not None else None
        items.append(PlaceNear(**read.model_dump(), distance_km=None if dist is None else round(dist, 1)))
    return PlacePage(items=items, total=total, limit=f.limit, offset=f.offset)


def get_public(db: Session, place_id: int) -> PlaceRead:
    place = db.scalar(select(Place).where(Place.id == place_id, Place.status == APPROVED))
    if place is None:
        raise PlaceNotFoundError("Local não encontrado")
    return _read(db, [place])[0]


def create_place(db: Session, user: User, data: PlaceCreate) -> Place:
    """Sugestão de qualquer usuário entra pendente; o administrador já cria aprovado."""
    found = set(db.scalars(select(Sport.id).where(Sport.id.in_(data.sport_ids))))
    if found != set(data.sport_ids):
        raise SportNotFoundError("Esporte não encontrado")
    admin = user.permission == PermissionType.ADMINISTRADOR
    place = Place(
        name=data.name, address=data.address, city=data.city, uf=data.uf, lat=data.lat, lng=data.lng,
        description=data.description or None, status=APPROVED if admin else PENDING, submitted_by=user.id,
    )
    db.add(place)
    db.flush()
    for sport_id in sorted(found):
        db.add(PlaceSport(place_id=place.id, sport_id=sport_id))
    db.flush()
    return place


def act(db: Session, place_id: int, action: str) -> None:
    place = db.scalar(select(Place).where(Place.id == place_id).with_for_update())
    if place is None:
        raise PlaceNotFoundError("Local não encontrado")
    if action == "delete":
        db.delete(place)
    else:
        place.status = APPROVED if action == "approve" else REJECTED
    db.flush()


def pending_count(db: Session) -> int:
    from sqlalchemy import func

    return db.scalar(select(func.count()).select_from(Place).where(Place.status == PENDING)) or 0


def read_one(db: Session, place: Place) -> PlaceRead:
    return _read(db, [place])[0]
