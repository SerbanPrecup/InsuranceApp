from __future__ import annotations

import logging
from datetime import date
from typing import Optional, List

from sqlalchemy.orm import Session

from app.models import PolicyStatus, BuildingType
from app.repositories.report_repository import (
    ReportRepository,
    ReportGroupBy,
    ReportFilters,
)
from app.services.errors import ValidationError

logger = logging.getLogger(__name__)


class ReportService:
    def __init__(self, session: Session):
        self.session = session
        self.report_repo = ReportRepository(session)

    def policy_report(
        self,
        *,
        group_by: ReportGroupBy,
        date_from: date,
        date_to: date,
        status: str | None = None,
        currency_code: Optional[str] = None,
        building_type: str | None = None,
    ) -> List[dict]:

        self._validate_date_range(date_from, date_to)

        if currency_code is not None:
            currency_code = currency_code.strip().upper()
            if not currency_code:
                raise ValidationError("currency is invalid")

        try:
            status_enum = PolicyStatus(status) if status is not None else None
        except ValueError:
            raise ValidationError("status is invalid")

        try:
            building_type_enum = (
                BuildingType(building_type)
                if building_type is not None
                else None
            )
        except ValueError:
            raise ValidationError("buildingType is invalid")

        filters = ReportFilters(
            date_from=date_from,
            date_to=date_to,
            status=status_enum,
            currency_code=currency_code,
            building_type=building_type_enum,
        )

        rows = self.report_repo.policy_report(
            group_by=group_by, filters=filters
        )

        logger.info(
            "Generated policy report group_by=%s rows=%s "
            "date_from=%s date_to=%s status=%s currency=%s "
            "building_type=%s",
            group_by,
            len(rows),
            date_from,
            date_to,
            status,
            currency_code,
            building_type,
        )
        return rows

    @staticmethod
    def _validate_date_range(date_from: date, date_to: date) -> None:
        if date_from is None or date_to is None:
            raise ValidationError("date_from and date_to are required")

        if date_from > date_to:
            raise ValidationError("date_from must be <= date_to")
