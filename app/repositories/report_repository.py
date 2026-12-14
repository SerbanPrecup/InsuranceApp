from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date
from enum import Enum
from typing import Optional, Any, Tuple, List

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import (
    PolicyModel,
    PolicyStatus,
    BuildingModel,
    CityModel,
    CountyModel,
    CountryModel,
    BrokerModel,
    CurrencyModel,
    BuildingType,
)

logger = logging.getLogger(__name__)


class ReportGroupBy(str, Enum):
    country = "country"
    county = "county"
    city = "city"
    broker = "broker"


@dataclass(frozen=True)
class ReportFilters:
    date_from: date
    date_to: date
    status: Optional[PolicyStatus] = None
    currency_code: Optional[str] = None
    building_type: Optional[BuildingType] = None


class ReportRepository:
    def __init__(self, session: Session):
        self.session = session

    def policy_report(
        self,
        *,
        group_by: ReportGroupBy,
        filters: ReportFilters,
    ) -> List[dict]:
        logger.debug(
            "ReportRepository.policy_report group_by=%s date_from=%s "
            "date_to=%s status=%s currency=%s building_type=%s",
            group_by,
            filters.date_from,
            filters.date_to,
            filters.status,
            filters.currency_code,
            filters.building_type,
        )

        group_key_col, group_name_col, base_stmt = self._base_stmt_for_group(
            group_by
        )

        currency_code_col = CurrencyModel.code

        total_final_premium_in_base_expr = (
            PolicyModel.final_premium * CurrencyModel.exchange_rate_to_base
        )

        stmt = (
            base_stmt.with_only_columns(
                group_key_col.label("group_key"),
                group_name_col.label("group_name"),
                currency_code_col.label("currency"),
                func.count(PolicyModel.id).label("policy_count"),
                func.sum(PolicyModel.final_premium).label(
                    "total_final_premium"
                ),
                func.sum(total_final_premium_in_base_expr).label(
                    "total_final_premium_in_base_currency"
                ),
            )
            .where(PolicyModel.start_date >= filters.date_from)
            .where(PolicyModel.end_date <= filters.date_to)
        )

        if filters.status is not None:
            stmt = stmt.where(PolicyModel.status == filters.status)

        if filters.currency_code:
            stmt = stmt.where(CurrencyModel.code == filters.currency_code)

        if filters.building_type is not None:
            stmt = stmt.where(
                BuildingModel.building_type == filters.building_type
            )

        stmt = stmt.group_by(
            group_key_col, group_name_col, currency_code_col
        ).order_by(group_name_col, currency_code_col)

        rows = self.session.execute(stmt).mappings().all()
        return [dict(r) for r in rows]

    def _base_stmt_for_group(
        self, group_by: ReportGroupBy
    ) -> Tuple[Any, Any, Any]:
        stmt = (
            select(PolicyModel)
            .join(BuildingModel, BuildingModel.id == PolicyModel.building_id)
            .join(CurrencyModel, CurrencyModel.id == PolicyModel.currency_id)
        )

        if group_by == ReportGroupBy.broker:
            stmt = stmt.join(
                BrokerModel, BrokerModel.id == PolicyModel.broker_id
            )
            group_key_col = BrokerModel.id
            # "Ana Popescu (BRK-01)": readable, and still unique per broker.
            group_name_col = (
                BrokerModel.name + " (" + BrokerModel.broker_code + ")"
            )

        elif group_by == ReportGroupBy.city:
            stmt = stmt.join(CityModel, CityModel.id == BuildingModel.city_id)
            group_key_col = CityModel.id
            group_name_col = CityModel.name

        elif group_by == ReportGroupBy.county:
            stmt = stmt.join(
                CityModel, CityModel.id == BuildingModel.city_id
            ).join(CountyModel, CountyModel.id == CityModel.county_id)
            group_key_col = CountyModel.id
            group_name_col = CountyModel.name

        elif group_by == ReportGroupBy.country:
            stmt = (
                stmt.join(CityModel, CityModel.id == BuildingModel.city_id)
                .join(CountyModel, CountyModel.id == CityModel.county_id)
                .join(CountryModel, CountryModel.id == CountyModel.country_id)
            )
            group_key_col = CountryModel.id
            group_name_col = CountryModel.name
        else:
            raise ValueError(f"Unsupported group_by: {group_by}")

        return group_key_col, group_name_col, stmt
