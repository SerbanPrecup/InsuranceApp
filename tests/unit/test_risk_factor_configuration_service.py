import pytest
from unittest.mock import Mock
from sqlalchemy.exc import IntegrityError

from app.services.risk_factor_configuration_service import (
    RiskFactorConfigurationService,
)
from app.services.errors import NotFoundError, ValidationError, ConflictError
from app.models import RiskFactorLevel
from tests.helpers import risk_factor_payload


def _mk_service_with_mocks():
    session = Mock()
    svc = RiskFactorConfigurationService(session)
    svc.repo = Mock()
    svc.geo_repo = Mock()
    svc.geo_repo.country_exists.return_value = True
    svc.geo_repo.county_exists.return_value = True
    svc.geo_repo.city_exists.return_value = True
    return svc, session


def _mk_cfg(
    cfg_id=1,
    level=RiskFactorLevel.city,
    reference_id="10",
    adj="0.10",
    is_active=True,
):
    cfg = Mock()
    cfg.id = cfg_id
    cfg.level = level
    cfg.reference_id = reference_id
    cfg.adjustment_percentage = adj
    cfg.is_active = is_active
    return cfg


def test_get_risk_factor_not_found_raises():
    svc, _ = _mk_service_with_mocks()
    svc.repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.get_risk_factor(123)


def test_create_risk_factor_invalid_level_raises_value_error():
    svc, _ = _mk_service_with_mocks()

    with pytest.raises(ValueError):
        svc.create_risk_factor(
            risk_factor_payload(
                level="nope",
                reference_id="10",
                adjustment_percentage="0.1",
            )
        )


def test_create_risk_factor_reference_must_exist_in_service():
    svc, _ = _mk_service_with_mocks()
    svc.geo_repo.city_exists.return_value = False

    with pytest.raises(NotFoundError):
        svc.create_risk_factor(
            risk_factor_payload(
                level="city",
                reference_id="10",
                adjustment_percentage="0.1",
            )
        )


def test_create_risk_factor_adjustment_not_validated_in_service():
    svc, session = _mk_service_with_mocks()
    svc.repo.find_by_level_and_reference.return_value = []
    svc.repo.add.side_effect = lambda cfg: cfg

    created = svc.create_risk_factor(
        risk_factor_payload(
            level="city",
            reference_id="10",
            adjustment_percentage=None,
        )
    )

    assert created.adjustment_percentage is None
    assert created.is_active is False
    session.commit.assert_called_once()


def test_create_risk_factor_active_duplicate_conflict():
    svc, _ = _mk_service_with_mocks()
    svc.repo.find_by_level_and_reference.return_value = [_mk_cfg(cfg_id=99)]

    with pytest.raises(ConflictError):
        svc.create_risk_factor(
            risk_factor_payload(
                level="city",
                reference_id="10",
                adjustment_percentage="0.10",
                is_active=True,
            )
        )


def test_create_risk_factor_success_adds_and_commits():
    svc, session = _mk_service_with_mocks()
    svc.repo.find_by_level_and_reference.return_value = []
    svc.repo.add.side_effect = lambda cfg: cfg

    created = svc.create_risk_factor(
        risk_factor_payload(
            level="city",
            reference_id=" 10 ",
            adjustment_percentage="0.10",
        )
    )

    svc.repo.add.assert_called_once()
    session.commit.assert_called_once()
    assert created.reference_id == " 10 "
    assert created.is_active is False


def test_create_risk_factor_integrity_error_rollbacks():
    svc, session = _mk_service_with_mocks()
    svc.repo.find_by_level_and_reference.return_value = []
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.create_risk_factor(
            risk_factor_payload(
                level="city",
                reference_id="10",
                adjustment_percentage="0.10",
            )
        )

    session.rollback.assert_called_once()


def test_update_risk_factor_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.update_risk_factor(1, {"reference_id": "10"})


def test_update_risk_factor_converts_is_active_to_bool():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=False)
    svc.repo.get_by_id.return_value = cfg
    svc.repo.find_by_level_and_reference.return_value = []

    res = svc.update_risk_factor(
        cfg.id,
        risk_factor_payload(
            level="city",
            reference_id="10",
            is_active=1,
        ),
    )

    assert res is cfg
    assert cfg.is_active is True
    session.commit.assert_called_once()


def test_update_risk_factor_active_duplicate_conflict():
    svc, _ = _mk_service_with_mocks()
    cfg = _mk_cfg(
        cfg_id=1, level=RiskFactorLevel.city, reference_id="10", is_active=True
    )
    svc.repo.get_by_id.return_value = cfg
    svc.repo.find_by_level_and_reference.return_value = [
        _mk_cfg(cfg_id=1, level=RiskFactorLevel.city, reference_id="10"),
        _mk_cfg(cfg_id=2, level=RiskFactorLevel.city, reference_id="10"),
    ]

    with pytest.raises(ConflictError):
        svc.update_risk_factor(
            cfg.id,
            risk_factor_payload(
                level="city",
                reference_id="10",
                adjustment_percentage="0.2",
                is_active=True,
            ),
        )


def test_update_risk_factor_success_commits():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=True, reference_id="10")
    svc.repo.get_by_id.return_value = cfg
    svc.repo.find_by_level_and_reference.return_value = [cfg]

    res = svc.update_risk_factor(
        cfg.id,
        risk_factor_payload(
            level="city",
            reference_id=" 11 ",
            adjustment_percentage="0.20",
            is_active=True,
        ),
    )

    assert res is cfg
    assert cfg.reference_id == " 11 "
    assert cfg.adjustment_percentage == "0.20"
    session.commit.assert_called_once()


def test_update_risk_factor_partial_payload_without_level_uses_existing_lvl():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg(
        is_active=False, level=RiskFactorLevel.city, reference_id="10"
    )
    svc.repo.get_by_id.return_value = cfg
    svc.repo.find_by_level_and_reference.return_value = []

    res = svc.update_risk_factor(
        cfg.id,
        {
            "reference_id": "1",
            "adjustment_percentage": "0.11",
            "is_active": True,
        },
    )

    assert res is cfg
    assert cfg.level == RiskFactorLevel.city
    assert cfg.reference_id == "1"
    assert cfg.adjustment_percentage == "0.11"
    assert cfg.is_active is True
    session.commit.assert_called_once()


def test_update_risk_factor_integrity_error_rollbacks():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg()
    svc.repo.get_by_id.return_value = cfg
    svc.repo.find_by_level_and_reference.return_value = [cfg]
    session.commit.side_effect = IntegrityError("x", "y", "z")

    with pytest.raises(ValidationError):
        svc.update_risk_factor(
            cfg.id,
            risk_factor_payload(
                level="city",
                reference_id="10",
                adjustment_percentage="0.20",
                is_active=True,
            ),
        )

    session.rollback.assert_called_once()


def test_deactivate_risk_factor_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.deactivate_risk_factor(1)


def test_deactivate_risk_factor_idempotent_no_commit_if_already_inactive():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=False)
    svc.repo.get_by_id.return_value = cfg

    res = svc.deactivate_risk_factor(cfg.id)

    assert res is cfg
    session.commit.assert_not_called()


def test_deactivate_risk_factor_success_commits():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=True)
    svc.repo.get_by_id.return_value = cfg

    res = svc.deactivate_risk_factor(cfg.id)

    assert res is cfg
    assert cfg.is_active is False
    session.commit.assert_called_once()


def test_activate_risk_factor_not_found():
    svc, _ = _mk_service_with_mocks()
    svc.repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        svc.activate_risk_factor(1)


def test_activate_risk_factor_idempotent_no_commit_if_already_active():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg(is_active=True)
    svc.repo.get_by_id.return_value = cfg

    res = svc.activate_risk_factor(cfg.id)

    assert res is cfg
    session.commit.assert_not_called()


def test_activate_risk_factor_conflict_if_duplicate_exists():
    svc, _ = _mk_service_with_mocks()
    cfg = _mk_cfg(
        cfg_id=1,
        is_active=False,
        level=RiskFactorLevel.city,
        reference_id="10",
    )
    svc.repo.get_by_id.return_value = cfg
    svc.repo.find_by_level_and_reference.return_value = [
        _mk_cfg(
            cfg_id=2,
            level=RiskFactorLevel.city,
            reference_id="10",
            is_active=True,
        )
    ]

    with pytest.raises(ConflictError):
        svc.activate_risk_factor(cfg.id)


def test_activate_risk_factor_success_commits():
    svc, session = _mk_service_with_mocks()
    cfg = _mk_cfg(
        cfg_id=1,
        is_active=False,
        level=RiskFactorLevel.city,
        reference_id="10",
    )
    svc.repo.get_by_id.return_value = cfg
    svc.repo.find_by_level_and_reference.return_value = []

    res = svc.activate_risk_factor(cfg.id)

    assert res is cfg
    assert cfg.is_active is True
    session.commit.assert_called_once()
