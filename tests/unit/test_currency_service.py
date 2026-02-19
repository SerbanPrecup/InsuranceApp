import pytest
from unittest.mock import Mock
from sqlalchemy.exc import IntegrityError

from app.services.currency_service import CurrencyService
from app.services.errors import ValidationError, NotFoundError, ConflictError
from tests.helpers import currency_payload


def _mk_service_with_mocks():
    session = Mock()
    repo = Mock()
    svc = CurrencyService(session=session, repo=repo)
    return svc, session, repo


def _mk_currency(
    currency_id=1,
    code="EUR",
    name="Euro",
    rate="4.95",
    is_active=True,
):
    c = Mock()
    c.id = currency_id
    c.code = code
    c.name = name
    c.exchange_rate_to_base = rate
    c.is_active = is_active
    return c


def test_create_currency_empty_code_raises():
    svc, session, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create_currency(
            currency_payload(
                code="",
                name="Euro",
                exchange_rate_to_base="4.95",
                is_active=True,
            )
        )

    session.commit.assert_not_called()


def test_create_currency_conflict_when_code_exists():
    svc, session, repo = _mk_service_with_mocks()
    repo.get_by_code.return_value = _mk_currency()

    with pytest.raises(ConflictError):
        svc.create_currency(
            currency_payload(
                code="EUR",
                name="Euro",
                exchange_rate_to_base="4.95",
            )
        )

    session.commit.assert_not_called()


def test_create_currency_empty_name_raises():
    svc, session, repo = _mk_service_with_mocks()
    repo.get_by_code.return_value = None

    with pytest.raises(ValidationError):
        svc.create_currency(
            currency_payload(
                code="EUR",
                name="",
                exchange_rate_to_base="4.95",
                is_active=True,
            )
        )

    session.commit.assert_not_called()


def test_create_currency_uses_payload_as_is_and_commits():
    svc, session, repo = _mk_service_with_mocks()
    repo.get_by_code.return_value = None
    repo.add.side_effect = lambda c: c

    currency = svc.create_currency(
        currency_payload(
            code=" eur ",
            name=" Euro ",
            exchange_rate_to_base="4.95",
            is_active=True,
        )
    )

    repo.add.assert_called_once()
    session.commit.assert_called_once()

    assert currency.code == " eur "
    assert currency.name == " Euro "
    assert currency.is_active is True


def test_create_currency_integrity_error_rollbacks():
    svc, session, repo = _mk_service_with_mocks()
    repo.get_by_code.return_value = None
    repo.add.side_effect = lambda c: c
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.create_currency(
            currency_payload(
                code="EUR",
                name="Euro",
                exchange_rate_to_base="4.95",
                is_active=True,
            )
        )

    session.rollback.assert_called_once()


def test_update_currency_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.update_currency(1, {"name": "X"})


def test_update_currency_code_cannot_be_changed():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = _mk_currency()

    with pytest.raises(ValidationError):
        svc.update_currency(1, {"code": "USD"})


def test_update_currency_updates_fields_and_commits():
    svc, session, repo = _mk_service_with_mocks()
    currency = _mk_currency()
    repo.get_by_id.return_value = currency

    res = svc.update_currency(
        currency.id,
        {
            "name": " Euro Updated ",
            "exchange_rate_to_base": "5.10",
        },
    )

    assert res is currency
    assert currency.name == " Euro Updated "
    assert currency.exchange_rate_to_base == "5.10"
    session.commit.assert_called_once()


def test_update_currency_integrity_error_rollbacks():
    svc, session, repo = _mk_service_with_mocks()
    currency = _mk_currency()
    repo.get_by_id.return_value = currency
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.update_currency(
            currency.id, {"name": "X", "exchange_rate_to_base": "4.99"}
        )

    session.rollback.assert_called_once()


def test_get_currency_by_id_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.get_currency_by_id(1)


def test_get_currency_by_id_ok():
    svc, _, repo = _mk_service_with_mocks()
    currency = _mk_currency(currency_id=7)
    repo.get_by_id.return_value = currency

    assert svc.get_currency_by_id(7) is currency


def test_list_currencies_delegates_to_repo_with_limit_offset():
    svc, _, repo = _mk_service_with_mocks()
    repo.list_paginated.return_value = ([_mk_currency()], 1)

    items, total = svc.list_currencies(page=2, page_size=10)

    assert len(items) == 1
    assert total == 1
    repo.list_paginated.assert_called_once_with(limit=10, offset=10)


def test_list_active_currencies_delegates_to_repo():
    svc, _, repo = _mk_service_with_mocks()
    repo.list_active.return_value = [_mk_currency(is_active=True)]

    res = svc.list_active_currencies()

    assert len(res) == 1
    repo.list_active.assert_called_once()


def test_activate_currency_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.activate_currency(1)


def test_activate_currency_idempotent():
    svc, session, repo = _mk_service_with_mocks()
    currency = _mk_currency(is_active=True)
    repo.get_by_id.return_value = currency

    res = svc.activate_currency(currency.id)

    assert res is currency
    session.commit.assert_not_called()


def test_activate_currency_sets_active_and_commits():
    svc, session, repo = _mk_service_with_mocks()
    currency = _mk_currency(is_active=False)
    repo.get_by_id.return_value = currency

    res = svc.activate_currency(currency.id)

    assert res is currency
    assert currency.is_active is True
    session.commit.assert_called_once()


def test_deactivate_currency_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.deactivate_currency(1)


def test_deactivate_currency_idempotent():
    svc, session, repo = _mk_service_with_mocks()
    currency = _mk_currency(is_active=False)
    repo.get_by_id.return_value = currency

    res = svc.deactivate_currency(currency.id)

    assert res is currency
    session.commit.assert_not_called()


def test_deactivate_currency_sets_inactive_and_commits():
    svc, session, repo = _mk_service_with_mocks()
    currency = _mk_currency(is_active=True)
    repo.get_by_id.return_value = currency

    res = svc.deactivate_currency(currency.id)

    assert res is currency
    assert currency.is_active is False
    session.commit.assert_called_once()


def test_to_limit_offset_invalid_page():
    with pytest.raises(ValidationError):
        CurrencyService._to_limit_offset(page=0, page_size=20)


def test_to_limit_offset_invalid_page_size():
    with pytest.raises(ValidationError):
        CurrencyService._to_limit_offset(page=1, page_size=0)
    with pytest.raises(ValidationError):
        CurrencyService._to_limit_offset(page=1, page_size=201)


def test_to_limit_offset_ok():
    limit, offset = CurrencyService._to_limit_offset(page=3, page_size=25)
    assert limit == 25
    assert offset == 50
