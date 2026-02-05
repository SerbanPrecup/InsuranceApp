import pytest
from datetime import date, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

from app.services.policy_service import PolicyService
from app.services.errors import ValidationError, NotFoundError
from app.models.policy import PolicyStatus
from app.models.broker import BrokerStatus


def make_calc_result(final_premium="123.45"):
    return SimpleNamespace(final_premium=Decimal(final_premium))


def make_building(owner_id=1):
    return SimpleNamespace(owner_id=owner_id)


def make_broker(status=BrokerStatus.active):
    return SimpleNamespace(status=status)


def make_currency(is_active=True):
    return SimpleNamespace(is_active=is_active)


def make_policy(
    status=PolicyStatus.draft,
    start_date=None,
    broker_id=10,
    currency_id=20,
    building_id=30,
    base_premium="100.00",
):
    return SimpleNamespace(
        id=1,
        policy_number="POL-TEST",
        status=status,
        start_date=start_date or date.today() + timedelta(days=1),
        broker_id=broker_id,
        currency_id=currency_id,
        building_id=building_id,
        base_premium=Decimal(base_premium),
        final_premium=Decimal("0"),
        activated_at=None,
        cancelled_at=None,
        cancellation_reason=None,
    )


def make_service_with_mocks():
    session = Mock()
    svc = PolicyService(session)

    svc.policy_repo = Mock()
    svc.client_repo = Mock()
    svc.building_repo = Mock()
    svc.broker_repo = Mock()
    svc.currency_repo = Mock()
    svc.calc_service = Mock()

    return svc, session


def test_create_draft_invalid_base_premium():
    svc, session = make_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create_draft(
            client_id=1,
            building_id=1,
            broker_id=1,
            currency_id=1,
            base_premium=Decimal("0"),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
        )

    session.commit.assert_not_called()


def test_create_draft_client_not_found():
    svc, _ = make_service_with_mocks()
    svc.client_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.create_draft(
            client_id=999,
            building_id=1,
            broker_id=1,
            currency_id=1,
            base_premium=Decimal("10"),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
        )


def test_create_draft_building_not_found():
    svc, _ = make_service_with_mocks()
    svc.client_repo.get_by_id.return_value = object()
    svc.building_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.create_draft(
            client_id=1,
            building_id=999,
            broker_id=1,
            currency_id=1,
            base_premium=Decimal("10"),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
        )


def test_create_draft_building_owner_mismatch():
    svc, _ = make_service_with_mocks()
    svc.client_repo.get_by_id.return_value = object()
    svc.building_repo.get_by_id.return_value = make_building(owner_id=7)

    with pytest.raises(ValidationError):
        svc.create_draft(
            client_id=1,
            building_id=2,
            broker_id=1,
            currency_id=1,
            base_premium=Decimal("10"),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
        )


def test_create_draft_broker_inactive():
    svc, _ = make_service_with_mocks()
    svc.client_repo.get_by_id.return_value = object()
    svc.building_repo.get_by_id.return_value = make_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = make_broker(status=BrokerStatus.inactive)

    with pytest.raises(ValidationError):
        svc.create_draft(
            client_id=1,
            building_id=2,
            broker_id=1,
            currency_id=1,
            base_premium=Decimal("10"),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
        )


def test_create_draft_currency_inactive():
    svc, _ = make_service_with_mocks()
    svc.client_repo.get_by_id.return_value = object()
    svc.building_repo.get_by_id.return_value = make_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = make_broker(status=BrokerStatus.active)
    svc.currency_repo.get_by_id.return_value = make_currency(is_active=False)

    with pytest.raises(ValidationError):
        svc.create_draft(
            client_id=1,
            building_id=2,
            broker_id=1,
            currency_id=1,
            base_premium=Decimal("10"),
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
        )


def test_create_draft_success_adds_and_commits():
    svc, session = make_service_with_mocks()
    svc.client_repo.get_by_id.return_value = object()
    svc.building_repo.get_by_id.return_value = make_building(owner_id=42)
    svc.broker_repo.get_by_id.return_value = make_broker(status=BrokerStatus.active)
    svc.currency_repo.get_by_id.return_value = make_currency(is_active=True)
    svc.calc_service.calculate.return_value = make_calc_result("150.00")
    svc.policy_repo.add.side_effect = lambda p: p

    policy = svc.create_draft(
        client_id=42,
        building_id=2,
        broker_id=3,
        currency_id=4,
        base_premium=Decimal("100.00"),
        start_date=date.today() + timedelta(days=1),
        end_date=date.today() + timedelta(days=10),
    )

    assert policy.status == PolicyStatus.draft
    assert policy.final_premium == Decimal("150.00")

    svc.policy_repo.add.assert_called_once()
    session.commit.assert_called_once()


def test_activate_policy_not_found():
    svc, _ = make_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.activate(123)


def test_activate_policy_wrong_status():
    svc, _ = make_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = make_policy(status=PolicyStatus.active)

    with pytest.raises(ValidationError):
        svc.activate(1)


def test_activate_policy_start_date_in_past():
    svc, _ = make_service_with_mocks()
    past = date.today() - timedelta(days=1)
    svc.policy_repo.get_by_id.return_value = make_policy(
        status=PolicyStatus.draft, start_date=past
    )

    with pytest.raises(ValidationError):
        svc.activate(1)


def test_activate_success_updates_fields_and_commits():
    svc, session = make_service_with_mocks()
    policy = make_policy(
        status=PolicyStatus.draft, start_date=date.today() + timedelta(days=1)
    )

    svc.policy_repo.get_by_id.return_value = policy
    svc.broker_repo.get_by_id.return_value = make_broker(status=BrokerStatus.active)
    svc.currency_repo.get_by_id.return_value = make_currency(is_active=True)
    svc.building_repo.get_by_id.return_value = make_building(owner_id=1)
    svc.calc_service.calculate.return_value = make_calc_result("222.22")

    res = svc.activate(1)

    assert res.status == PolicyStatus.active
    assert res.final_premium == Decimal("222.22")
    assert res.activated_at is not None
    session.commit.assert_called_once()


def test_cancel_policy_not_found():
    svc, _ = make_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.cancel(123, reason="x")


def test_cancel_wrong_status():
    svc, _ = make_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = make_policy(status=PolicyStatus.draft)

    with pytest.raises(ValidationError):
        svc.cancel(1, reason="nope")


def test_cancel_empty_reason():
    svc, _ = make_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = make_policy(status=PolicyStatus.active)

    with pytest.raises(ValidationError):
        svc.cancel(1, reason="   ")


def test_cancel_success_sets_fields_and_commits():
    svc, session = make_service_with_mocks()
    policy = make_policy(status=PolicyStatus.active)
    svc.policy_repo.get_by_id.return_value = policy

    res = svc.cancel(1, reason="  customer request  ")

    assert res.status == PolicyStatus.cancelled
    assert res.cancelled_at is not None
    assert res.cancellation_reason == "customer request"
    session.commit.assert_called_once()
