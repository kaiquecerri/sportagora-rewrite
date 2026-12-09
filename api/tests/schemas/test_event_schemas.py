from datetime import UTC, datetime, timedelta

import pytest
from pydantic import ValidationError

from app.schemas import AddressIn, EventCreate, EventFilters, EventUpdate


def _base(**over):
    start = datetime.now(UTC) + timedelta(days=2)
    data = {
        "sport_id": 1,
        "title": "  Racha  ",
        "description": " desc ",
        "starts_at": start,
        "ends_at": start + timedelta(hours=1),
        "address": {"uf": " sp ", "city": " Barueri ", "street": " Rua A "},
    }
    data.update(over)
    return data


def test_create_normalizes_fields():
    e = EventCreate(**_base())
    assert e.title == "Racha" and e.description == "desc"
    assert e.address.uf == "SP" and e.address.city == "Barueri"


@pytest.mark.parametrize(
    "over",
    [
        {"sport_id": 0},
        {"title": "a"},
        {"description": "   "},
        {"description": "x" * 20001},
        {"starts_at": datetime(2030, 1, 1, 10)},  # sem fuso
        {"starts_at": datetime.now(UTC) - timedelta(hours=1)},
        {"extra": 1},
    ],
)
def test_create_invalid(over):
    with pytest.raises(ValidationError):
        EventCreate(**_base(**over))


def test_create_ends_must_be_after_start():
    start = datetime.now(UTC) + timedelta(days=2)
    with pytest.raises(ValidationError):
        EventCreate(**_base(starts_at=start, ends_at=start))


@pytest.mark.parametrize(
    "addr",
    [
        {"uf": "S", "city": "Barueri", "street": "Rua A"},
        {"uf": "S1", "city": "Barueri", "street": "Rua A"},
        {"uf": "SP", "city": " ", "street": "Rua A"},
        {"uf": "SP", "city": "Barueri", "street": "Rua A", "cep": "123"},
        {"uf": "SP", "city": "Barueri", "street": "Rua A", "latitude": 91},
        {"uf": "SP", "city": "Barueri", "street": "Rua A", "longitude": -181},
        {"uf": "SP", "city": "Barueri", "street": "Rua A", "x": 1},
        {"uf": "SP", "city": "Barueri"},  # rua é obrigatória
        {"uf": "SP", "city": "Barueri", "street": " "},
        {"uf": "SP", "city": "Barueri", "street": None},
    ],
)
def test_address_invalid(addr):
    with pytest.raises(ValidationError):
        AddressIn(**addr)


def test_address_valid_full():
    a = AddressIn(uf="sp", city="Barueri", street="  Rua A ", cep="06400000", latitude=-23.5, longitude=-46.8)
    assert a.cep == "06400000" and a.street == "Rua A"


def test_update_all_optional_and_tracks_unset():
    u = EventUpdate()
    assert u.model_dump(exclude_unset=True) == {}
    assert EventUpdate(title="Novo").model_dump(exclude_unset=True) == {"title": "Novo"}


def test_update_dates_order_when_both_given():
    s = datetime.now(UTC) + timedelta(days=2)
    with pytest.raises(ValidationError):
        EventUpdate(starts_at=s, ends_at=s - timedelta(hours=1))
    EventUpdate(ends_at=s)  # sozinho: o service compara com o salvo


def test_filters_defaults_and_limits():
    f = EventFilters()
    assert (f.limit, f.offset) == (20, 0)
    for bad in ({"limit": 51}, {"limit": 0}, {"offset": -1}, {"offset": 10_001}, {"x": 1}):
        with pytest.raises(ValidationError):
            EventFilters(**bad)


def test_filters_range():
    a = datetime(2030, 1, 1, tzinfo=UTC)
    with pytest.raises(ValidationError):
        EventFilters(starts_from=a, starts_to=a - timedelta(days=1))
