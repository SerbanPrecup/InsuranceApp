from unittest.mock import Mock

from datetime import date

from app.services.report_service import ReportService
from app.repositories.report_repository import (
    ReportRepository,
    ReportGroupBy,
)
from app.models import PolicyStatus, BuildingType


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
        currency_code="EUR",
        building_type="residential",
    )

    assert result == [{"group_key": 1}]

    repo.policy_report.assert_called_once()

    _, kwargs = repo.policy_report.call_args

    filters = kwargs["filters"]

    assert kwargs["group_by"] == ReportGroupBy.country
    assert filters.date_from == date(2026, 2, 1)
    assert filters.date_to == date(2026, 2, 10)
    assert filters.status == PolicyStatus.active
    assert filters.currency_code == "EUR"
    assert filters.building_type == BuildingType.residential


def test_policy_report_without_optional_filters():
    session = Mock()
    repo = Mock(spec=ReportRepository)
    repo.policy_report.return_value = []

    svc = ReportService(session)
    svc.report_repo = repo

    result = svc.policy_report(
        group_by=ReportGroupBy.city,
        date_from=date(2026, 1, 1),
        date_to=date(2026, 1, 31),
    )

    assert result == []
    repo.policy_report.assert_called_once()

    _, kwargs = repo.policy_report.call_args
    filters = kwargs["filters"]

    assert kwargs["group_by"] == ReportGroupBy.city
    assert filters.date_from == date(2026, 1, 1)
    assert filters.date_to == date(2026, 1, 31)
    assert filters.status is None
    assert filters.currency_code is None
    assert filters.building_type is None


def test_policy_report_returns_repository_rows_unchanged():
    session = Mock()
    repo = Mock(spec=ReportRepository)
    repo_rows = [
        {"group_key": 10, "group_name": "B1", "policy_count": 3},
        {"group_key": 11, "group_name": "B2", "policy_count": 7},
    ]
    repo.policy_report.return_value = repo_rows

    svc = ReportService(session)
    svc.report_repo = repo

    result = svc.policy_report(
        group_by=ReportGroupBy.broker,
        date_from=date(2026, 2, 1),
        date_to=date(2026, 2, 28),
        status="expired",
        currency_code="RON",
        building_type="office",
    )

    assert result is repo_rows
