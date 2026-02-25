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

        status_enum = PolicyStatus(status) if status is not None else None

        building_type_enum = (
            BuildingType(building_type) if building_type is not None else None
        )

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
