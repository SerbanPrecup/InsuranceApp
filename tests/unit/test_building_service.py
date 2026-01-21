import pytest

from app.services.building_service import BuildingService
from app.services.errors import NotFoundError

from tests.helpers import seed_minimal_geo


def test_create_building_for_nonexistent_client_raises(db_session):
    svc = BuildingService(db_session)
    _, _, city = seed_minimal_geo(db_session)

    payload = {
        "city_id": city.id,
        "street": "NoOwner St",
        "number": "1",
        "building_type": "residential",
        "insured_value": "1000",
    }

    with pytest.raises(NotFoundError):
        svc.create_building_for_client(99999, payload)


def test_create_and_get_building(db_session):
    from app.models import ClientModel

    client = ClientModel(client_type="individual", name="C", identifier="CID")
    db_session.add(client)
    db_session.flush()

    _, _, city = seed_minimal_geo(db_session)

    svc = BuildingService(db_session)
    payload = {
        "city_id": city.id,
        "street": "Main St",
        "number": "2",
        "building_type": "residential",
        "insured_value": "2000",
    }

    b = svc.create_building_for_client(client.id, payload)
    assert b.id is not None

    fetched = svc.get_building_by_id(b.id)
    assert fetched.id == b.id
    assert fetched.owner_id == client.id


def test_list_client_buildings_invalid_page(db_session):
    from app.models import ClientModel

    svc = BuildingService(db_session)
    client = ClientModel(client_type="individual", name="C", identifier="CID_X")
    db_session.add(client)
    db_session.flush()
    with pytest.raises(Exception):
        svc.list_client_buildings(client.id, page=0)
    with pytest.raises(Exception):
        svc.list_client_buildings(client.id, page_size=0)
    with pytest.raises(Exception):
        svc.list_client_buildings(client.id, page_size=101)


def test_create_building_invalid_insured_value(db_session):
    from app.models import ClientModel
    from app.services.errors import ValidationError

    svc = BuildingService(db_session)
    client = ClientModel(client_type="individual", name="C", identifier="CID2")
    db_session.add(client)
    from tests.helpers import seed_minimal_geo

    _, _, city = seed_minimal_geo(db_session)
    db_session.flush()
    payload = {
        "city_id": city.id,
        "street": "Main St",
        "number": "1",
        "building_type": "residential",
        "insured_value": "not_a_number",
    }
    with pytest.raises(ValidationError) as exc:
        svc.create_building_for_client(client.id, payload)
    assert "insured_value" in exc.value.errors


def test_create_building_negative_insured_value(db_session):
    from app.models import ClientModel
    from app.services.errors import ValidationError

    svc = BuildingService(db_session)
    client = ClientModel(client_type="individual", name="C", identifier="CID3")
    db_session.add(client)
    from tests.helpers import seed_minimal_geo

    _, _, city = seed_minimal_geo(db_session)
    db_session.flush()
    payload = {
        "city_id": city.id,
        "street": "Main St",
        "number": "1",
        "building_type": "residential",
        "insured_value": -100,
    }
    with pytest.raises(ValidationError) as exc:
        svc.create_building_for_client(client.id, payload)
    assert "insured_value" in exc.value.errors


def test_create_building_missing_fields(db_session):
    from app.models import ClientModel
    from app.services.errors import ValidationError

    svc = BuildingService(db_session)
    client = ClientModel(client_type="individual", name="C", identifier="CID4")
    db_session.add(client)
    from tests.helpers import seed_minimal_geo

    _, _, city = seed_minimal_geo(db_session)
    db_session.flush()
    payload = {"city_id": city.id}
    with pytest.raises(ValidationError) as exc:
        svc.create_building_for_client(client.id, payload)
    for field in ("street", "number", "building_type", "insured_value"):
        assert field in exc.value.errors


def test_update_building_invalid_city(db_session):
    from app.models import ClientModel
    from app.services.errors import ValidationError

    svc = BuildingService(db_session)
    client = ClientModel(client_type="individual", name="C", identifier="CID5")
    db_session.add(client)
    from tests.helpers import seed_minimal_geo

    _, _, city = seed_minimal_geo(db_session)
    db_session.flush()
    payload = {
        "city_id": city.id,
        "street": "Main St",
        "number": "1",
        "building_type": "residential",
        "insured_value": 1000,
    }
    building = svc.create_building_for_client(client.id, payload)
    with pytest.raises(ValidationError) as exc:
        svc.update_building(building.id, {"city_id": 99999})
    assert "city_id" in exc.value.errors


def test_update_building_invalid_insured_value(db_session):
    from app.models import ClientModel
    from app.services.errors import ValidationError

    svc = BuildingService(db_session)
    client = ClientModel(client_type="individual", name="C", identifier="CID6")
    db_session.add(client)
    from tests.helpers import seed_minimal_geo

    _, _, city = seed_minimal_geo(db_session)
    db_session.flush()
    payload = {
        "city_id": city.id,
        "street": "Main St",
        "number": "1",
        "building_type": "residential",
        "insured_value": 1000,
    }
    building = svc.create_building_for_client(client.id, payload)
    with pytest.raises(ValidationError) as exc:
        svc.update_building(building.id, {"insured_value": "not_a_number"})
    assert "insured_value" in exc.value.errors
    with pytest.raises(ValidationError) as exc:
        svc.update_building(building.id, {"insured_value": -1})
    assert "insured_value" in exc.value.errors
