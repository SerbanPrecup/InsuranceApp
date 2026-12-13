from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from app.models import BuildingModel, RiskFactorLevel
from app.repositories.fee_configuration_repository import (
    FeeConfigurationRepository,
)
from app.repositories.risk_factor_configuration_repository import (
    RiskFactorConfigurationRepository,
)


@dataclass(frozen=True)
class PremiumCalculationResult:
    base_premium: Decimal
    total_percentage: Decimal
    final_premium: Decimal
    fee_percentage: Decimal = Decimal("0")
    risk_percentage: Decimal = Decimal("0")
    broker_percentage: Decimal = Decimal("0")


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
        broker_commission_percentage: Decimal | None = None,
    ) -> PremiumCalculationResult:
        fees = self.fee_repo.list_active(at_date=at_date)
        fee_fraction = sum((f.percentage for f in fees), Decimal("0"))

        city_id = str(building.city_id)
        county_id = str(building.city.county_id) if building.city else None
        country_id = (
            str(building.city.county.country_id) if building.city else None
        )
        btype = building.building_type.value

        risk_fraction = Decimal("0")

        risk_fraction += self._sum_risks(RiskFactorLevel.city, city_id)
        if county_id:
            risk_fraction += self._sum_risks(RiskFactorLevel.county, county_id)
        if country_id:
            risk_fraction += self._sum_risks(
                RiskFactorLevel.country, country_id
            )
        risk_fraction += self._sum_risks(RiskFactorLevel.building_type, btype)

        broker_fraction = broker_commission_percentage or Decimal("0")

        total_fraction = fee_fraction + risk_fraction + broker_fraction

        final_prem = (base_premium * (Decimal("1") + total_fraction)).quantize(
            Decimal("0.01")
        )
        return PremiumCalculationResult(
            base_premium=base_premium,
            total_percentage=total_fraction,
            final_premium=final_prem,
            fee_percentage=fee_fraction,
            risk_percentage=risk_fraction,
            broker_percentage=broker_fraction,
        )

    def _sum_risks(self, level: RiskFactorLevel, reference_id: str) -> Decimal:
        rows = self.risk_repo.find_by_level_and_reference(level, reference_id)
        return sum((r.adjustment_percentage for r in rows), Decimal("0"))
