from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.models import BuildingModel
from app.repositories.fee_configuration_repository import FeeConfigurationRepository
from app.repositories.risk_factor_configuration_repository import (
    RiskFactorConfigurationRepository,
)
from app.models.risk_factor_configuration import RiskFactorLevel


@dataclass(frozen=True)
class PremiumCalculationResult:
    base_premium: Decimal
    total_percentage: Decimal
    final_premium: Decimal


class PolicyCalculationService:
    def __init__(
        self,
        fee_repo: FeeConfigurationRepository,
        risk_repo: RiskFactorConfigurationRepository,
    ):
        self.fee_repo = fee_repo
        self.risk_repo = risk_repo

    def calculate(
        self,
        *,
        base_premium: Decimal,
        building: BuildingModel,
        at_date: date,
    ) -> PremiumCalculationResult:
        fees = self.fee_repo.list_active(at_date=at_date)
        fee_pct = sum((f.percentage for f in fees), Decimal("0"))

        city_id = str(building.city_id)
        county_id = str(building.city.county_id) if building.city else None
        country_id = str(building.city.county.country_id) if building.city else None
        btype = building.building_type.value

        risk_pct = Decimal("0")

        risk_pct += self._sum_risks(RiskFactorLevel.city, city_id)
        if county_id:
            risk_pct += self._sum_risks(RiskFactorLevel.county, county_id)
        if country_id:
            risk_pct += self._sum_risks(RiskFactorLevel.country, country_id)
        risk_pct += self._sum_risks(RiskFactorLevel.building_type, btype)

        total_pct = fee_pct + risk_pct

        final_prem = (
            base_premium * (Decimal("1") + (total_pct / Decimal("100")))
        ).quantize(Decimal("0.01"))
        return PremiumCalculationResult(
            base_premium=base_premium,
            total_percentage=total_pct,
            final_premium=final_prem,
        )

    def _sum_risks(self, level: RiskFactorLevel, reference_id: str) -> Decimal:
        rows = self.risk_repo.find_by_level_and_reference(level, reference_id)
        return sum((r.adjustment_percentage for r in rows), Decimal("0"))
