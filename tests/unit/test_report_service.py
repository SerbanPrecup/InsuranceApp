import pytest
from unittest.mock import Mock

from datetime import date

from app.services.report_service import ReportService
from app.services.errors import ValidationError
from app.repositories.report_repository import (
    ReportRepository,
    ReportGroupBy,
)
from app.models import PolicyStatus, BuildingType


def test_policy_report_invalid_date_range():
    session = Mock()
    repo = Mock(spec=ReportRepository)

    svc = ReportService(session)
    svc.report_repo = repo

    with pytest.raises(ValidationError):
        svc.policy_report(
            group_by=ReportGroupBy.city,
            date_from=date(2026, 2, 10),
            date_to=date(2026, 2, 1),
        )


def test_policy_report_invalid_status():
    session = Mock()
    repo = Mock(spec=ReportRepository)

    svc = ReportService(session)
    svc.report_repo = repo

    with pytest.raises(ValidationError):
        svc.policy_report(
            group_by=ReportGroupBy.city,
            date_from=date(2026, 2, 1),
            date_to=date(2026, 2, 10),
            status="invalid",
        )


def test_policy_report_invalid_building_type():
    session = Mock()
    repo = Mock(spec=ReportRepository)

    svc = ReportService(session)
    svc.report_repo = repo

    with pytest.raises(ValidationError):
        svc.policy_report(
            group_by=ReportGroupBy.city,
            date_from=date(2026, 2, 1),
            date_to=date(2026, 2, 10),
            building_type="castle",
        )


def test_policy_report_invalid_currency():
    session = Mock()
    repo = Mock(spec=ReportRepository)

    svc = ReportService(session)
    svc.report_repo = repo

    with pytest.raises(ValidationError):
        svc.policy_report(
            group_by=ReportGroupBy.city,
            date_from=date(2026, 2, 1),
            date_to=date(2026, 2, 10),
            currency_code="   ",
        )


def test_policy_report_success():
    session = Mock()
    repo = Mock(spec=ReportRepository)
    repo.policy_report.return_value = [{"group_key": 1}]

    svc = ReportService(session)
    svc.report_repo = repo

    result = svc.policy_report(
        group_by=ReportGroupBy.country,
        date_from=date(2026, 2, 1),
        date_to=date(2026, 2, 10),
        status="active",
        currency_code="eur",
        building_type="residential",
    )

    assert result == [{"group_key": 1}]

    repo.policy_report.assert_called_once()

    _, kwargs = repo.policy_report.call_args

    filters = kwargs["filters"]

    assert filters.status == PolicyStatus.active
    assert filters.currency_code == "EUR"
    assert filters.building_type == BuildingType.residential
