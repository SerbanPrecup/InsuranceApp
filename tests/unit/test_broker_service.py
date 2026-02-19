import pytest
from unittest.mock import Mock
from sqlalchemy.exc import IntegrityError

from app.services.broker_service import BrokerService
from app.services.errors import ValidationError, NotFoundError, ConflictError
from app.models import BrokerStatus
from tests.helpers import broker_payload


def _mk_service_with_mocks():
    session = Mock()
    svc = BrokerService(session)

    svc.broker_repo = Mock()

    return svc, session


def _mk_broker(
    broker_id=1,
    broker_code="BRK001",
    name="Broker SRL",
    email="a@b.com",
    phone="123",
    status=BrokerStatus.active,
    commission_percentage=0.05,
):
    b = Mock()
    b.id = broker_id
    b.broker_code = broker_code
    b.name = name
    b.email = email
    b.phone = phone
    b.status = status
    b.commission_percentage = commission_percentage
    return b


def test_create_broker_conflict_uses_raw_broker_code_value():
    svc, session = _mk_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = _mk_broker()

    with pytest.raises(ConflictError):
        svc.create_broker(broker_payload(broker_code="   ", name="X"))

    session.commit.assert_not_called()


def test_create_broker_missing_status_raises_value_error():
    svc, session = _mk_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = None

    with pytest.raises(ValueError):
        svc.create_broker({"broker_code": "BRK1", "name": "   "})

    session.commit.assert_not_called()


def test_create_broker_conflict_when_code_exists():
    svc, session = _mk_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = _mk_broker()

    with pytest.raises(ConflictError):
        svc.create_broker(broker_payload(broker_code="BRK1", name="Broker"))

    session.commit.assert_not_called()


def test_create_broker_invalid_status_string():
    svc, session = _mk_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = None

    with pytest.raises(ValueError):
        svc.create_broker(
            {"broker_code": "BRK1", "name": "Broker", "status": "nope"}
        )

    session.commit.assert_not_called()


def test_create_broker_uses_payload_as_is_and_commits():
    svc, session = _mk_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = None
    svc.broker_repo.get_by_email.return_value = None
    svc.broker_repo.get_by_phone.return_value = None

    svc.broker_repo.add.side_effect = lambda b: b

    broker = svc.create_broker(
        {
            **broker_payload(
                broker_code="  BRK1  ",
                name="  Broker Name  ",
                email="  test@example.com  ",
                phone="   ",
                commission_percentage=0.035,
            ),
            "status": "active",
        }
    )

    svc.broker_repo.add.assert_called_once()
    session.commit.assert_called_once()

    assert broker.broker_code == "  BRK1  "
    assert broker.name == "Broker Name"
    assert broker.email == "  test@example.com  "
    assert broker.phone == "   "
    assert broker.status == BrokerStatus.active


def test_create_broker_integrity_error_rollbacks():
    svc, session = _mk_service_with_mocks()
    svc.broker_repo.get_by_code.return_value = None
    svc.broker_repo.add.side_effect = lambda b: b
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.create_broker(
            {"broker_code": "BRK1", "name": "Broker", "status": "active"}
        )

    session.rollback.assert_called_once()


def test_update_broker_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.broker_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.update_broker(1, {"name": "X"})


def test_update_broker_code_cannot_be_changed():
    svc, _ = _mk_service_with_mocks()
    svc.broker_repo.get_by_id.return_value = _mk_broker()

    with pytest.raises(ValidationError):
        svc.update_broker(1, {"broker_code": "NEW"})


def test_update_broker_allows_empty_name():
    svc, session = _mk_service_with_mocks()
    svc.broker_repo.get_by_id.return_value = _mk_broker()

    updated = svc.update_broker(1, {"name": "   "})

    assert updated.name == "   "
    session.commit.assert_called_once()


def test_update_broker_updates_fields_and_commits():
    svc, session = _mk_service_with_mocks()
    broker = _mk_broker(
        email="old@x.com", phone="111", commission_percentage=0.01
    )
    svc.broker_repo.get_by_id.return_value = broker
    svc.broker_repo.get_by_email.return_value = None
    svc.broker_repo.get_by_phone.return_value = None

    res = svc.update_broker(
        broker.id,
        {
            "name": "  New Name ",
            "email": "  new@x.com ",
            "phone": "   ",
            "commission_percentage": 0.0225,
        },
    )

    assert res is broker
    assert broker.name == "  New Name "
    assert broker.email == "  new@x.com "
    assert broker.phone == "   "
    assert broker.commission_percentage == pytest.approx(0.0225)
    session.commit.assert_called_once()


def test_update_broker_integrity_error_rollbacks():
    svc, session = _mk_service_with_mocks()
    broker = _mk_broker()
    svc.broker_repo.get_by_id.return_value = broker
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.update_broker(broker.id, {"name": "X"})

    session.rollback.assert_called_once()


def test_get_broker_by_id_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.broker_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.get_broker_by_id(1)


def test_get_broker_by_id_ok():
    svc, _ = _mk_service_with_mocks()
    broker = _mk_broker(broker_id=7)
    svc.broker_repo.get_by_id.return_value = broker

    assert svc.get_broker_by_id(7) is broker


def test_activate_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.broker_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.activate(1)


def test_activate_idempotent_when_already_active():
    svc, session = _mk_service_with_mocks()
    broker = _mk_broker(status=BrokerStatus.active)
    svc.broker_repo.get_by_id.return_value = broker

    res = svc.activate(broker.id)

    assert res is broker
    session.commit.assert_not_called()


def test_activate_changes_status_and_commits():
    svc, session = _mk_service_with_mocks()
    broker = _mk_broker(status=BrokerStatus.inactive)
    svc.broker_repo.get_by_id.return_value = broker

    res = svc.activate(broker.id)

    assert res is broker
    assert broker.status == BrokerStatus.active
    session.commit.assert_called_once()


def test_deactivate_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.broker_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.deactivate(1)


def test_deactivate_idempotent_when_already_inactive():
    svc, session = _mk_service_with_mocks()
    broker = _mk_broker(status=BrokerStatus.inactive)
    svc.broker_repo.get_by_id.return_value = broker

    res = svc.deactivate(broker.id)

    assert res is broker
    session.commit.assert_not_called()


def test_deactivate_changes_status_and_commits():
    svc, session = _mk_service_with_mocks()
    broker = _mk_broker(status=BrokerStatus.active)
    svc.broker_repo.get_by_id.return_value = broker

    res = svc.deactivate(broker.id)

    assert res is broker
    assert broker.status == BrokerStatus.inactive
    session.commit.assert_called_once()


def test_to_limit_offset_invalid_page():
    with pytest.raises(ValidationError):
        BrokerService._to_limit_offset(page=0, page_size=20)


def test_to_limit_offset_invalid_page_size():
    with pytest.raises(ValidationError):
        BrokerService._to_limit_offset(page=1, page_size=0)
    with pytest.raises(ValidationError):
        BrokerService._to_limit_offset(page=1, page_size=201)


def test_list_brokers_delegates_to_repo():
    svc, _ = _mk_service_with_mocks()
    svc.broker_repo.list_paginated.return_value = ([_mk_broker(1)], 1)

    items, total = svc.list_brokers(page=2, page_size=5)

    assert total == 1
    assert len(items) == 1
    svc.broker_repo.list_paginated.assert_called_once_with(limit=5, offset=5)
