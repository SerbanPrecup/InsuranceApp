import pytest
from unittest.mock import Mock

from app.services.broker_service import BrokerService
from app.services.errors import ValidationError, NotFoundError
from app.models.broker import BrokerStatus
from app.repositories.broker_repository import BrokerRepository


def make_broker(status=BrokerStatus.active):
    b = Mock()
    b.id = 1
    b.broker_code = "B1"
    b.name = "Name"
    b.email = None
    b.phone = None
    b.status = status
    b.commission_percentage = None
    return b


def make_service_with_mocks():
    session = Mock()
    svc = BrokerService(session)
    svc.broker_repo = Mock(spec=BrokerRepository)
    return svc, session


def test_create_missing_code_raises_validation():
    svc, session = make_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create(broker_code="   ", name="X")

    session.commit.assert_not_called()


def test_create_duplicate_code_raises_validation():
    svc, session = make_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = make_broker()

    with pytest.raises(ValidationError):
        svc.create(broker_code="B1", name="X")

    session.commit.assert_not_called()


def test_create_success_adds_and_commits():
    svc, session = make_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = None
    svc.broker_repo.add.side_effect = lambda b: b

    created = svc.create(broker_code="  b1  ", name="  John  ")

    svc.broker_repo.add.assert_called_once()
    session.commit.assert_called_once()
    assert created.broker_code.strip() == "b1" or created.broker_code.strip() == "B1"


def test_update_not_found_raises():
    svc, _ = make_service_with_mocks()
    svc.broker_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.update(999, name="X")


def test_update_empty_name_raises_validation():
    svc, _ = make_service_with_mocks()
    broker = make_broker()
    svc.broker_repo.get_by_id.return_value = broker

    with pytest.raises(ValidationError):
        svc.update(broker.id, name="   ")


def test_activate_idempotent_does_not_commit():
    svc, session = make_service_with_mocks()
    broker = make_broker(status=BrokerStatus.active)
    svc.broker_repo.get_by_id.return_value = broker

    res = svc.activate(broker.id)
    assert res is broker
    session.commit.assert_not_called()


def test_activate_sets_active_and_commits():
    svc, session = make_service_with_mocks()
    broker = make_broker(status=BrokerStatus.inactive)
    svc.broker_repo.get_by_id.return_value = broker

    res = svc.activate(broker.id)
    assert res.status == BrokerStatus.active
    session.commit.assert_called_once()


def test_deactivate_sets_inactive_and_commits():
    svc, session = make_service_with_mocks()
    broker = make_broker(status=BrokerStatus.active)
    svc.broker_repo.get_by_id.return_value = broker

    res = svc.deactivate(broker.id)
    assert res.status == BrokerStatus.inactive
    session.commit.assert_called_once()
