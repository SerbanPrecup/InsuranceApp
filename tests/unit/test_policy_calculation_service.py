from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import Mock

from app.services.policy_calculation_service import PolicyCalculationService
from app.models.risk_factor_configuration import RiskFactorLevel


def make_building():
    county = SimpleNamespace(country_id=100, id=10)
    city = SimpleNamespace(county_id=10, county=county, id=1)

    building_type = SimpleNamespace(value="residential")

    building = SimpleNamespace(
        city_id=1,
        city=city,
        building_type=building_type,
    )
    return building


def test_calculate_applies_fees_and_risks_and_quantizes():
    fee_repo = Mock()
    risk_repo = Mock()

    fee_repo.list_active.return_value = [
        SimpleNamespace(percentage=Decimal("2.5")),
        SimpleNamespace(percentage=Decimal("1.25")),
    ]

    def risk_side_effect(level, reference_id):
        if level == RiskFactorLevel.city:
            return [SimpleNamespace(adjustment_percentage=Decimal("10"))]
        if level == RiskFactorLevel.county:
            return [SimpleNamespace(adjustment_percentage=Decimal("5"))]
        if level == RiskFactorLevel.country:
            return [SimpleNamespace(adjustment_percentage=Decimal("2"))]
        if level == RiskFactorLevel.building_type:
            return [SimpleNamespace(adjustment_percentage=Decimal("3"))]
        return []

    risk_repo.find_by_level_and_reference.side_effect = risk_side_effect

    svc = PolicyCalculationService(fee_repo=fee_repo, risk_repo=risk_repo)

    building = make_building()
    result = svc.calculate(
        base_premium=Decimal("100.00"),
        building=building,
        at_date=SimpleNamespace(),
    )

    assert result.total_percentage == Decimal("23.75")

    assert result.final_premium == Decimal("123.75")

    fee_repo.list_active.assert_called_once()
    assert risk_repo.find_by_level_and_reference.call_count == 4


def test_calculate_handles_missing_city_nested_objects():
    fee_repo = Mock()
    risk_repo = Mock()

    fee_repo.list_active.return_value = []
    risk_repo.find_by_level_and_reference.return_value = []

    svc = PolicyCalculationService(fee_repo=fee_repo, risk_repo=risk_repo)

    building = SimpleNamespace(
        city_id=1,
        city=None,
        building_type=SimpleNamespace(value="residential"),
    )

    result = svc.calculate(
        base_premium=Decimal("10.00"),
        building=building,
        at_date=SimpleNamespace(),
    )

    assert result.total_percentage == Decimal("0")
    assert result.final_premium == Decimal("10.00")
