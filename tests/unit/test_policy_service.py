import pytest
from unittest.mock import Mock
from datetime import date, timedelta
from decimal import Decimal

from app.services.policy_service import PolicyService
from app.services.errors import ValidationError, NotFoundError
from app.models import PolicyStatus, BrokerStatus


def _mk_service_with_mocks():
    session = Mock()
    svc = PolicyService(session)

    svc.policy_repo = Mock()
    svc.client_repo = Mock()
    svc.building_repo = Mock()
    svc.broker_repo = Mock()
    svc.currency_repo = Mock()
    svc.fee_repo = Mock()
    svc.risk_repo = Mock()
    svc.calc_service = Mock()

    return svc, session


def _mk_client(client_id=1):
    c = Mock()
    c.id = client_id
    return c


def _mk_building(building_id=1, owner_id=1):
    b = Mock()
    b.id = building_id
    b.owner_id = owner_id
    b.city_id = 10
    b.building_type = Mock()
    b.building_type.value = "residential"
    b.city = None
    return b


def _mk_broker(
    broker_id=1,
    status=BrokerStatus.active,
    commission_percentage=Decimal("0"),
):
    br = Mock()
    br.id = broker_id
    br.status = status
    br.commission_percentage = commission_percentage
    return br


def _mk_currency(currency_id=1, is_active=True):
    cur = Mock()
    cur.id = currency_id
    cur.is_active = is_active
    return cur


def _mk_policy(policy_id=1, status=PolicyStatus.draft):
    p = Mock()
    p.id = policy_id
    p.status = status
    p.policy_number = "POL-TEST"
    p.broker_id = 1
    p.currency_id = 1
    p.building_id = 1
    p.base_premium = Decimal("100.00")
    p.start_date = date.today() + timedelta(days=1)
    p.end_date = p.start_date + timedelta(days=10)
    p.final_premium = Decimal("110.00")
    p.activated_at = None
    p.cancelled_at = None
    p.cancellation_reason = None
    return p


def test_get_policy_by_id_not_found_raises():
    svc, _ = _mk_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.get_policy_by_id(999)

    svc.policy_repo.get_by_id.assert_called_once_with(999)


def test_get_policy_by_id_returns_model():
    svc, _ = _mk_service_with_mocks()
    policy = _mk_policy(policy_id=7)
    svc.policy_repo.get_by_id.return_value = policy

    res = svc.get_policy_by_id(7)
    assert res is policy


def test_create_draft_does_not_validate_base_premium_or_dates_in_service():
    svc, session = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    building = _mk_building(owner_id=1)
    svc.building_repo.get_by_id.return_value = building
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.active
    )
    svc.currency_repo.get_by_id.return_value = _mk_currency(is_active=True)
    calc_res = Mock()
    calc_res.final_premium = Decimal("1.00")
    svc.calc_service.calculate.return_value = calc_res
    svc.policy_repo.add.side_effect = lambda p: p

    created = svc.create_draft(
        {
            "base_premium": Decimal("0"),
            "start_date": date.today(),
            "end_date": date.today(),
            "client_id": 1,
            "building_id": 1,
            "broker_id": 1,
            "currency_id": 1,
        }
    )

    assert created.base_premium == Decimal("0")
    assert created.start_date == created.end_date
    session.commit.assert_called_once()


def test_create_draft_client_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.create_draft(
            {
                "base_premium": Decimal("10"),
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=1),
                "client_id": 999,
                "building_id": 1,
                "broker_id": 1,
                "currency_id": 1,
            }
        )


def test_create_draft_building_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.create_draft(
            {
                "base_premium": Decimal("10"),
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=1),
                "client_id": 1,
                "building_id": 999,
                "broker_id": 1,
                "currency_id": 1,
            }
        )


def test_create_draft_building_not_belong_to_client():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(
        building_id=1, owner_id=2
    )

    with pytest.raises(ValidationError):
        svc.create_draft(
            {
                "base_premium": Decimal("10"),
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=1),
                "client_id": 1,
                "building_id": 1,
                "broker_id": 1,
                "currency_id": 1,
            }
        )


def test_create_draft_broker_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.create_draft(
            {
                "base_premium": Decimal("10"),
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=1),
                "client_id": 1,
                "building_id": 1,
                "broker_id": 999,
                "currency_id": 1,
            }
        )


def test_create_draft_broker_inactive_forbidden():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.inactive
    )

    with pytest.raises(ValidationError):
        svc.create_draft(
            {
                "base_premium": Decimal("10"),
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=1),
                "client_id": 1,
                "building_id": 1,
                "broker_id": 1,
                "currency_id": 1,
            }
        )


def test_create_draft_currency_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.active
    )
    svc.currency_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.create_draft(
            {
                "base_premium": Decimal("10"),
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=1),
                "client_id": 1,
                "building_id": 1,
                "broker_id": 1,
                "currency_id": 999,
            }
        )


def test_create_draft_currency_inactive_forbidden():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.active
    )
    svc.currency_repo.get_by_id.return_value = _mk_currency(is_active=False)

    with pytest.raises(ValidationError):
        svc.create_draft(
            {
                "base_premium": Decimal("10"),
                "start_date": date.today(),
                "end_date": date.today() + timedelta(days=1),
                "client_id": 1,
                "building_id": 1,
                "broker_id": 1,
                "currency_id": 1,
            }
        )


def test_create_draft_success_adds_policy_and_commits():
    svc, session = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    building = _mk_building(owner_id=1)
    svc.building_repo.get_by_id.return_value = building
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.active
    )
    svc.currency_repo.get_by_id.return_value = _mk_currency(is_active=True)

    calc_res = Mock()
    calc_res.final_premium = Decimal("123.45")
    svc.calc_service.calculate.return_value = calc_res

    svc.policy_repo.add.side_effect = lambda p: p

    payload = {
        "base_premium": Decimal("100.00"),
        "start_date": date.today() + timedelta(days=1),
        "end_date": date.today() + timedelta(days=30),
        "client_id": 1,
        "building_id": 1,
        "broker_id": 1,
        "currency_id": 1,
    }

    created = svc.create_draft(payload)

    svc.policy_repo.add.assert_called_once()
    session.commit.assert_called_once()

    assert created.status == PolicyStatus.draft
    assert str(created.policy_number).startswith("POL-")
    assert created.final_premium == Decimal("123.45")

    svc.calc_service.calculate.assert_called_once()
    _, kwargs = svc.calc_service.calculate.call_args
    assert kwargs["building"] is building
    assert kwargs["base_premium"] == Decimal("100.00")
    assert kwargs["broker_commission_percentage"] == Decimal("0")


def test_activate_policy_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.activate(1)


def test_activate_only_draft_allowed():
    svc, _ = _mk_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = _mk_policy(
        status=PolicyStatus.active
    )

    with pytest.raises(ValidationError):
        svc.activate(1)


def test_activate_start_date_in_past_forbidden():
    svc, _ = _mk_service_with_mocks()
    p = _mk_policy(status=PolicyStatus.draft)
    p.start_date = date.today() - timedelta(days=1)
    svc.policy_repo.get_by_id.return_value = p

    with pytest.raises(ValidationError):
        svc.activate(p.id)


def test_activate_broker_inactive_forbidden():
    svc, _ = _mk_service_with_mocks()
    p = _mk_policy(status=PolicyStatus.draft)
    svc.policy_repo.get_by_id.return_value = p
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.inactive
    )

    with pytest.raises(ValidationError):
        svc.activate(p.id)


def test_activate_currency_inactive_forbidden():
    svc, _ = _mk_service_with_mocks()
    p = _mk_policy(status=PolicyStatus.draft)
    svc.policy_repo.get_by_id.return_value = p
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.active
    )
    svc.currency_repo.get_by_id.return_value = _mk_currency(is_active=False)

    with pytest.raises(ValidationError):
        svc.activate(p.id)


def test_activate_building_not_found():
    svc, _ = _mk_service_with_mocks()
    p = _mk_policy(status=PolicyStatus.draft)
    svc.policy_repo.get_by_id.return_value = p
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.active
    )
    svc.currency_repo.get_by_id.return_value = _mk_currency(is_active=True)
    svc.building_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.activate(p.id)


def test_activate_success_sets_status_and_commits():
    svc, session = _mk_service_with_mocks()
    p = _mk_policy(status=PolicyStatus.draft)
    svc.policy_repo.get_by_id.return_value = p
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.active
    )
    svc.currency_repo.get_by_id.return_value = _mk_currency(is_active=True)
    building = _mk_building(owner_id=1)
    svc.building_repo.get_by_id.return_value = building

    calc_res = Mock()
    calc_res.final_premium = Decimal("222.22")
    svc.calc_service.calculate.return_value = calc_res
    res = svc.activate(p.id)

    svc.calc_service.calculate.assert_called_once()
    _, kwargs = svc.calc_service.calculate.call_args
    assert kwargs["broker_commission_percentage"] == Decimal("0")
    assert res.status == PolicyStatus.active
    assert res.final_premium == Decimal("222.22")
    assert res.activated_at is not None
    session.commit.assert_called_once()


def test_cancel_policy_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.cancel(1, reason="x")


def test_cancel_only_active_allowed():
    svc, _ = _mk_service_with_mocks()
    svc.policy_repo.get_by_id.return_value = _mk_policy(
        status=PolicyStatus.draft
    )

    with pytest.raises(ValidationError):
        svc.cancel(1, reason="x")


def test_cancel_reason_is_not_validated_in_service():
    svc, session = _mk_service_with_mocks()
    p = _mk_policy(status=PolicyStatus.active)
    svc.policy_repo.get_by_id.return_value = p

    res = svc.cancel(p.id, reason="   ")

    assert res is p
    assert p.cancellation_reason == "   "
    session.commit.assert_called_once()


def test_cancel_success_sets_fields_and_commits():
    svc, session = _mk_service_with_mocks()
    p = _mk_policy(status=PolicyStatus.active)
    svc.policy_repo.get_by_id.return_value = p

    res = svc.cancel(p.id, reason="client request")

    assert res.status == PolicyStatus.cancelled
    assert res.cancelled_at is not None
    assert res.cancellation_reason == "client request"
    session.commit.assert_called_once()


def test_list_policies_invalid_page_or_page_size():
    svc, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.list_policies(page=0, page_size=10)

    with pytest.raises(ValidationError):
        svc.list_policies(page=1, page_size=0)

    with pytest.raises(ValidationError):
        svc.list_policies(page=1, page_size=101)


def test_list_policies_invalid_dates_format():
    svc, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.list_policies(start_date="2026/01/01")

    with pytest.raises(ValidationError):
        svc.list_policies(end_date="not-a-date")


def test_list_policies_end_before_start():
    svc, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.list_policies(start_date="2026-02-10", end_date="2026-02-01")


def test_list_policies_invalid_status():
    svc, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.list_policies(status="nope")


def test_list_policies_delegates_to_repo_with_parsed_args():
    svc, _ = _mk_service_with_mocks()
    expected = ([_mk_policy(1)], 1)
    svc.policy_repo.list_by_filters.return_value = expected

    items, total = svc.list_policies(
        client_id=10,
        broker_id=20,
        status="draft",
        start_date="2026-02-01",
        end_date="2026-02-28",
        page=2,
        page_size=5,
    )

    assert items == expected[0]
    assert total == expected[1]

    svc.policy_repo.list_by_filters.assert_called_once()
    _, kwargs = svc.policy_repo.list_by_filters.call_args
    assert kwargs["client_id"] == 10
    assert kwargs["broker_id"] == 20
    assert kwargs["status"] == PolicyStatus.draft
    assert kwargs["start_date"] == date(2026, 2, 1)
    assert kwargs["end_date"] == date(2026, 2, 28)
    assert kwargs["limit"] == 5
    assert kwargs["offset"] == 5


def _preview_payload():
    return {
        "base_premium": Decimal("100"),
        "start_date": date.today() + timedelta(days=1),
        "end_date": date.today() + timedelta(days=30),
        "client_id": 1,
        "building_id": 1,
        "broker_id": 1,
        "currency_id": 1,
    }


def test_preview_returns_calculation_without_saving():
    svc, session = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        commission_percentage=Decimal("0.05")
    )
    svc.currency_repo.get_by_id.return_value = _mk_currency(is_active=True)
    calc_res = Mock()
    svc.calc_service.calculate.return_value = calc_res

    res = svc.preview(_preview_payload())

    assert res is calc_res
    _, kwargs = svc.calc_service.calculate.call_args
    assert kwargs["broker_commission_percentage"] == Decimal("0.05")
    svc.policy_repo.add.assert_not_called()
    session.commit.assert_not_called()


def test_preview_rejects_building_of_other_client():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(owner_id=2)

    with pytest.raises(ValidationError):
        svc.preview(_preview_payload())


def test_preview_rejects_inactive_broker():
    svc, _ = _mk_service_with_mocks()
    svc.client_repo.get_by_id.return_value = _mk_client(1)
    svc.building_repo.get_by_id.return_value = _mk_building(owner_id=1)
    svc.broker_repo.get_by_id.return_value = _mk_broker(
        status=BrokerStatus.inactive
    )

    with pytest.raises(ValidationError):
        svc.preview(_preview_payload())
