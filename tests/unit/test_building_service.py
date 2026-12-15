import pytest
from unittest.mock import Mock
from sqlalchemy.exc import IntegrityError

from app.services.building_service import BuildingService
from app.services.errors import ConflictError, NotFoundError, ValidationError
from app.models.building import BuildingModel, BuildingType, RiskIndicator
from app.repositories.building_repository import BuildingRepository
from app.repositories.client_repository import ClientRepository
from app.repositories.geography_repository import GeographyRepository


def make_dummy_building(owner_id=1):
    return BuildingModel(
        owner_id=owner_id,
        city_id=1,
        street="Street",
        number="1",
        construction_year=2000,
        floors=1,
        surface_area=10,
        insured_value=1000,
        building_type=BuildingType.residential,
    )


def test_list_client_buildings_client_not_found():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    client_repo = Mock(spec=ClientRepository)
    client_repo.get_by_id.return_value = None

    svc = BuildingService(session, repo=repo, client_repo=client_repo)

    with pytest.raises(NotFoundError):
        svc.list_client_buildings(client_id=999, page=1, page_size=10)


def test_get_building_by_id_not_found():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    repo.get_by_id.return_value = None

    svc = BuildingService(session, repo=repo)

    with pytest.raises(NotFoundError):
        svc.get_building_by_id(123)


def test_create_building_client_not_found():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    client_repo = Mock(spec=ClientRepository)
    geo_repo = Mock(spec=GeographyRepository)
    client_repo.get_by_id.return_value = None

    svc = BuildingService(
        session, repo=repo, client_repo=client_repo, geo_repo=geo_repo
    )

    with pytest.raises(NotFoundError):
        svc.create_building_for_client(
            1,
            {
                "city_id": 1,
                "street": "X",
                "number": "1",
                "insured_value": 100,
                "building_type": "residential",
            },
        )


def test_create_building_allows_missing_risk_indicator():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    client_repo = Mock(spec=ClientRepository)
    geo_repo = Mock(spec=GeographyRepository)
    client_repo.get_by_id.return_value = object()
    geo_repo.city_exists.return_value = True
    repo.add.side_effect = lambda b: b

    svc = BuildingService(
        session, repo=repo, client_repo=client_repo, geo_repo=geo_repo
    )

    building = svc.create_building_for_client(
        1,
        {
            "city_id": 1,
            "street": "X",
            "number": "1",
            "insured_value": 100,
            "building_type": "residential",
        },
    )

    assert building.risk_indicator is None
    session.commit.assert_called_once()


def test_create_building_invalid_building_type():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    client_repo = Mock(spec=ClientRepository)
    geo_repo = Mock(spec=GeographyRepository)
    client_repo.get_by_id.return_value = object()
    geo_repo.city_exists.return_value = True

    svc = BuildingService(
        session, repo=repo, client_repo=client_repo, geo_repo=geo_repo
    )

    with pytest.raises(ValueError):
        svc.create_building_for_client(
            1,
            {
                "city_id": 1,
                "street": "X",
                "number": "1",
                "insured_value": 100,
                "building_type": "invalid",
                "risk_indicator": "flood_zone",
            },
        )


def test_create_building_invalid_risk_indicator():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    client_repo = Mock(spec=ClientRepository)
    geo_repo = Mock(spec=GeographyRepository)
    client_repo.get_by_id.return_value = object()
    geo_repo.city_exists.return_value = True

    svc = BuildingService(
        session, repo=repo, client_repo=client_repo, geo_repo=geo_repo
    )

    with pytest.raises(ValueError):
        svc.create_building_for_client(
            1,
            {
                "city_id": 1,
                "street": "X",
                "number": "1",
                "insured_value": 100,
                "building_type": "residential",
                "risk_indicator": "nope",
            },
        )


def test_create_building_success():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    client_repo = Mock(spec=ClientRepository)
    geo_repo = Mock(spec=GeographyRepository)
    client_repo.get_by_id.return_value = object()
    geo_repo.city_exists.return_value = True
    repo.add.side_effect = lambda b: b

    svc = BuildingService(
        session, repo=repo, client_repo=client_repo, geo_repo=geo_repo
    )

    payload = {
        "city_id": 1,
        "street": "Main",
        "number": "10",
        "insured_value": 150000,
        "building_type": "residential",
        "risk_indicator": "flood_zone",
    }

    building = svc.create_building_for_client(42, payload)

    assert isinstance(building, BuildingModel)
    assert building.owner_id == 42
    assert building.building_type == BuildingType.residential
    assert building.risk_indicator == RiskIndicator.flood_zone

    repo.add.assert_called_once()
    session.commit.assert_called_once()


def test_create_building_integrity_error_rollbacks():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    client_repo = Mock(spec=ClientRepository)
    geo_repo = Mock(spec=GeographyRepository)
    client_repo.get_by_id.return_value = object()
    geo_repo.city_exists.return_value = True
    repo.add.side_effect = lambda b: b
    session.commit.side_effect = IntegrityError(
        "stmt", "params", Exception("db")
    )

    svc = BuildingService(
        session, repo=repo, client_repo=client_repo, geo_repo=geo_repo
    )

    with pytest.raises(ValidationError):
        svc.create_building_for_client(
            1,
            {
                "city_id": 1,
                "street": "X",
                "number": "1",
                "insured_value": 100,
                "building_type": "residential",
                "risk_indicator": "flood_zone",
            },
        )

    session.rollback.assert_called_once()


def test_update_building_not_found():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    repo.get_by_id.return_value = None

    svc = BuildingService(session, repo=repo)

    with pytest.raises(NotFoundError):
        svc.update_building(999, {})


def test_update_building_owner_change_forbidden():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    existing = make_dummy_building(owner_id=7)
    repo.get_by_id.return_value = existing

    svc = BuildingService(session, repo=repo)

    with pytest.raises(ValidationError):
        svc.update_building(existing.id, {"owner_id": 123})


def test_update_building_risk_indicator_none_is_allowed():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    geo_repo = Mock(spec=GeographyRepository)
    existing = make_dummy_building(owner_id=7)
    existing.risk_indicator = RiskIndicator.flood_zone
    repo.get_by_id.return_value = existing

    svc = BuildingService(session, repo=repo, geo_repo=geo_repo)

    updated = svc.update_building(existing.id, {"risk_indicator": None})
    assert updated.risk_indicator is None
    session.commit.assert_called_once()


def test_update_building_invalid_building_type():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    geo_repo = Mock(spec=GeographyRepository)
    existing = make_dummy_building(owner_id=7)
    repo.get_by_id.return_value = existing

    svc = BuildingService(session, repo=repo, geo_repo=geo_repo)

    with pytest.raises(ValueError):
        svc.update_building(existing.id, {"building_type": "invalid"})


def test_update_building_integrity_error_rollbacks():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    existing = make_dummy_building(owner_id=7)
    repo.get_by_id.return_value = existing
    session.commit.side_effect = IntegrityError(
        "stmt", "params", Exception("db")
    )

    svc = BuildingService(session, repo=repo)

    with pytest.raises(ValidationError):
        svc.update_building(existing.id, {"street": "X"})

    session.rollback.assert_called_once()


def test_delete_building_refused_when_it_has_policies():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    repo.get_by_id.return_value = make_dummy_building()
    repo.has_policies.return_value = True

    svc = BuildingService(session, repo=repo)

    with pytest.raises(ConflictError):
        svc.delete_building(1)
    repo.delete.assert_not_called()
    session.commit.assert_not_called()


def test_delete_building_without_policies():
    session = Mock()
    repo = Mock(spec=BuildingRepository)
    building = make_dummy_building()
    repo.get_by_id.return_value = building
    repo.has_policies.return_value = False

    BuildingService(session, repo=repo).delete_building(1)

    repo.delete.assert_called_once_with(building)
    session.commit.assert_called_once()


def test_delete_building_not_found():
    repo = Mock(spec=BuildingRepository)
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        BuildingService(Mock(), repo=repo).delete_building(404)
