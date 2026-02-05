import pytest
from decimal import Decimal
from unittest.mock import Mock

from app.services.currency_service import CurrencyService
from app.services.errors import ValidationError, NotFoundError
from app.repositories.currency_repository import CurrencyRepository


def make_currency(is_active=True):
    c = Mock()
    c.id = 1
    c.code = "EUR"
    c.name = "Euro"
    c.exchange_rate_to_base = Decimal("1.00")
    c.is_active = is_active
    return c


def make_service_with_mocks():
    session = Mock()
    svc = CurrencyService(session)
    svc.currency_repo = Mock(spec=CurrencyRepository)
    return svc, session


def test_create_invalid_code_raises_validation():
    svc, session = make_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create(code="   ", name="Euro", exchange_rate_to_base=Decimal("1"))

    session.commit.assert_not_called()


def test_create_duplicate_code_raises_validation():
    svc, session = make_service_with_mocks()
    svc.currency_repo.get_by_code.return_value = make_currency()

    with pytest.raises(ValidationError):
        svc.create(code="eur", name="Euro", exchange_rate_to_base=Decimal("1"))

    session.commit.assert_not_called()


def test_create_success_uppercases_code_and_commits():
    svc, session = make_service_with_mocks()
    svc.currency_repo.get_by_code.return_value = None
    svc.currency_repo.add.side_effect = lambda c: c

    created = svc.create(
        code=" eur ", name=" Euro ", exchange_rate_to_base=Decimal("4.50")
    )

    svc.currency_repo.add.assert_called_once()
    session.commit.assert_called_once()
    assert created.code == "EUR"
    assert created.name == "Euro"


def test_update_not_found_raises_not_found():
    svc, _ = make_service_with_mocks()
    svc.currency_repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.update(999, name="X")


def test_update_invalid_rate_raises_validation():
    svc, _ = make_service_with_mocks()
    currency = make_currency()
    svc.currency_repo.get_by_id.return_value = currency

    with pytest.raises(ValidationError):
        svc.update(currency.id, exchange_rate_to_base=Decimal("0"))


def test_activate_idempotent_does_not_commit():
    svc, session = make_service_with_mocks()
    currency = make_currency(is_active=True)
    svc.currency_repo.get_by_id.return_value = currency

    res = svc.activate(currency.id)
    assert res is currency
    session.commit.assert_not_called()


def test_deactivate_sets_false_and_commits():
    svc, session = make_service_with_mocks()
    currency = make_currency(is_active=True)
    svc.currency_repo.get_by_id.return_value = currency

    res = svc.deactivate(currency.id)
    assert res.is_active is False
    session.commit.assert_called_once()
