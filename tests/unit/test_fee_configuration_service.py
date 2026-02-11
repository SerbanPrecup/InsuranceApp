import pytest
from unittest.mock import Mock
from datetime import date
from sqlalchemy.exc import IntegrityError

from app.services.fee_configuration_service import FeeConfigurationService
from app.services.errors import ValidationError, NotFoundError, ConflictError
from app.models import FeeType


def _mk_service_with_mocks():
    session = Mock()
    repo = Mock()
    svc = FeeConfigurationService(session=session, repo=repo)
    return svc, session, repo


def _mk_cfg(
    cfg_id=1,
    name="Fee",
    fee_type=FeeType.broker_commission,
    percentage="0.05",
    effective_from=None,
    effective_to=None,
    is_active=True,
):
    cfg = Mock()
    cfg.id = cfg_id
    cfg.name = name
    cfg.fee_type = fee_type
    cfg.percentage = percentage
    cfg.effective_from = effective_from
    cfg.effective_to = effective_to
    cfg.is_active = is_active
    return cfg


def test_to_limit_offset_invalid_page():
    with pytest.raises(ValidationError):
        FeeConfigurationService._to_limit_offset(page=0, page_size=20)


def test_to_limit_offset_invalid_page_size():
    with pytest.raises(ValidationError):
        FeeConfigurationService._to_limit_offset(page=1, page_size=0)
    with pytest.raises(ValidationError):
        FeeConfigurationService._to_limit_offset(page=1, page_size=201)


def test_to_limit_offset_ok():
    limit, offset = FeeConfigurationService._to_limit_offset(
        page=3, page_size=10
    )
    assert limit == 10
    assert offset == 20


def test_get_fee_configuration_by_id_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.get_fee_configuration_by_id(1)


def test_get_fee_configuration_by_id_ok():
    svc, _, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(cfg_id=7)
    repo.get_by_id.return_value = cfg

    assert svc.get_fee_configuration_by_id(7) is cfg


def test_list_fee_configurations_delegates_to_repo_with_limit_offset():
    svc, _, repo = _mk_service_with_mocks()
    repo.list_paginated.return_value = ([_mk_cfg(1)], 1)

    items, total = svc.list_fee_configurations(page=2, page_size=5)

    assert total == 1
    assert len(items) == 1
    repo.list_paginated.assert_called_once_with(limit=5, offset=5)


def test_list_active_fee_configurations_delegates_to_repo():
    svc, _, repo = _mk_service_with_mocks()
    repo.list_active.return_value = [_mk_cfg(1)]

    res = svc.list_active_fee_configurations(at_date=date(2026, 2, 8))

    assert len(res) == 1
    repo.list_active.assert_called_once_with(at_date=date(2026, 2, 8))


def test_create_fee_configuration_name_required():
    svc, _, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create_fee_configuration(
            {
                "name": "   ",
                "fee_type": "broker_commission",
                "percentage": "0.1",
            }
        )


def test_create_fee_configuration_fee_type_invalid():
    svc, _, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create_fee_configuration(
            {"name": "X", "fee_type": "nope", "percentage": "0.1"}
        )


def test_create_fee_configuration_percentage_required():
    svc, _, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create_fee_configuration(
            {"name": "X", "fee_type": "broker_commission"}
        )


def test_create_fee_configuration_effective_dates_order():
    svc, _, _ = _mk_service_with_mocks()

    with pytest.raises(ValidationError):
        svc.create_fee_configuration(
            {
                "name": "X",
                "fee_type": "broker_commission",
                "percentage": "0.1",
                "effective_from": date(2026, 2, 10),
                "effective_to": date(2026, 2, 1),
            }
        )


def test_create_fee_configuration_overlap_conflict_when_active(monkeypatch):
    svc, _, _ = _mk_service_with_mocks()

    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: True)

    with pytest.raises(ConflictError):
        svc.create_fee_configuration(
            {
                "name": "X",
                "fee_type": "broker_commission",
                "percentage": "0.1",
                "is_active": True,
            }
        )


def test_create_fee_configuration_no_overlap_if_inactive(monkeypatch):
    svc, session, repo = _mk_service_with_mocks()

    overlap_spy = Mock(return_value=True)
    monkeypatch.setattr(svc, "_has_active_overlap", overlap_spy)

    repo.add.side_effect = lambda cfg: cfg

    cfg = svc.create_fee_configuration(
        {
            "name": "X",
            "fee_type": "broker_commission",
            "percentage": "0.1",
            "is_active": False,
        }
    )

    overlap_spy.assert_not_called()
    repo.add.assert_called_once()
    session.commit.assert_called_once()
    assert cfg.is_active is False


def test_create_fee_configuration_success_commits(monkeypatch):
    svc, session, repo = _mk_service_with_mocks()
    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: False)

    repo.add.side_effect = lambda cfg: cfg

    cfg = svc.create_fee_configuration(
        {
            "name": "  Broker commission  ",
            "fee_type": "broker_commission",
            "percentage": "0.05",
            "effective_from": date(2026, 2, 1),
            "effective_to": date(2026, 12, 31),
        }
    )

    repo.add.assert_called_once()
    session.commit.assert_called_once()
    assert cfg.name == "Broker commission"
    assert cfg.fee_type == FeeType.broker_commission


def test_create_fee_configuration_integrity_error_rollbacks(monkeypatch):
    svc, session, repo = _mk_service_with_mocks()
    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: False)

    repo.add.side_effect = lambda cfg: cfg
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.create_fee_configuration(
            {"name": "X", "fee_type": "broker_commission", "percentage": "0.1"}
        )

    session.rollback.assert_called_once()


def test_update_fee_configuration_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.update_fee_configuration(1, {"name": "X"})


def test_update_fee_configuration_skips_none_fields_and_commits(monkeypatch):
    svc, session, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(
        cfg_id=1,
        effective_from=date(2026, 2, 1),
        effective_to=date(2026, 2, 10),
        is_active=True,
    )
    repo.get_by_id.return_value = cfg

    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: False)

    res = svc.update_fee_configuration(
        1,
        {
            "name": None,
            "percentage": "0.20",
        },
    )

    assert res is cfg
    assert cfg.percentage == "0.20"
    session.commit.assert_called_once()


def test_update_fee_configuration_effective_dates_order_validation():
    svc, _, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(
        cfg_id=1,
        effective_from=date(2026, 2, 10),
        effective_to=date(2026, 2, 1),
        is_active=True,
    )
    repo.get_by_id.return_value = cfg

    with pytest.raises(ValidationError):
        svc.update_fee_configuration(1, {})


def test_update_fee_configuration_overlap_conflict_when_active(monkeypatch):
    svc, _, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(cfg_id=1, is_active=True)
    repo.get_by_id.return_value = cfg

    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: True)

    with pytest.raises(ConflictError):
        svc.update_fee_configuration(1, {"percentage": "0.2"})


def test_update_fee_configuration_integrity_error_rollbacks(monkeypatch):
    svc, session, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(cfg_id=1, is_active=True)
    repo.get_by_id.return_value = cfg

    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: False)
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.update_fee_configuration(1, {"percentage": "0.2"})

    session.rollback.assert_called_once()


def test_activate_fee_configuration_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.activate_fee_configuration(1)


def test_activate_fee_configuration_idempotent():
    svc, session, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=True)
    repo.get_by_id.return_value = cfg

    res = svc.activate_fee_configuration(cfg.id)

    assert res is cfg
    session.commit.assert_not_called()


def test_activate_fee_configuration_overlap_conflict(monkeypatch):
    svc, _, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=False)
    repo.get_by_id.return_value = cfg

    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: True)

    with pytest.raises(ConflictError):
        svc.activate_fee_configuration(cfg.id)


def test_activate_fee_configuration_success_commits(monkeypatch):
    svc, session, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=False)
    repo.get_by_id.return_value = cfg

    monkeypatch.setattr(svc, "_has_active_overlap", lambda **kwargs: False)

    res = svc.activate_fee_configuration(cfg.id)

    assert res is cfg
    assert cfg.is_active is True
    session.commit.assert_called_once()


def test_deactivate_fee_configuration_not_found():
    svc, _, repo = _mk_service_with_mocks()
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.deactivate_fee_configuration(1)


def test_deactivate_fee_configuration_idempotent():
    svc, session, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=False)
    repo.get_by_id.return_value = cfg

    res = svc.deactivate_fee_configuration(cfg.id)

    assert res is cfg
    session.commit.assert_not_called()


def test_deactivate_fee_configuration_success_commits():
    svc, session, repo = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=True)
    repo.get_by_id.return_value = cfg

    res = svc.deactivate_fee_configuration(cfg.id)

    assert res is cfg
    assert cfg.is_active is False
    session.commit.assert_called_once()
