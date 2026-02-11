from datetime import date
from decimal import Decimal
from unittest.mock import Mock, call

from app.services.policy_calculation_service import PolicyCalculationService
from app.models import RiskFactorLevel


def _mk_fee(pct: str):
    f = Mock()
    f.percentage = Decimal(pct)
    return f


def _mk_risk(adj: str):
    r = Mock()
    r.adjustment_percentage = Decimal(adj)
    return r


def _mk_building_full():
    building = Mock()
    building.city_id = 10

    building.building_type = Mock()
    building.building_type.value = "residential"

    city = Mock()
    city.county_id = 20

    county = Mock()
    county.country_id = 30

    city.county = county
    county.country = Mock()

    building.city = city
    return building


def _mk_building_no_city():
    building = Mock()
    building.city_id = 10

    building.building_type = Mock()
    building.building_type.value = "residential"

    building.city = None
    return building


def test_calculate_no_fees_no_risks_returns_base_premium():
    fee_repo = Mock()
    risk_repo = Mock()

    fee_repo.list_active.return_value = []
    risk_repo.find_by_level_and_reference.return_value = []

    svc = PolicyCalculationService(fee_repo=fee_repo, risk_repo=risk_repo)
    building = _mk_building_full()
    at = date(2026, 2, 8)

    res = svc.calculate(
        base_premium=Decimal("100.00"), building=building, at_date=at
    )

    assert res.base_premium == Decimal("100.00")
    assert res.total_percentage == Decimal("0")
    assert res.final_premium == Decimal("100.00")

    fee_repo.list_active.assert_called_once_with(at_date=at)


def test_calculate_applies_fees_and_risks_and_rounds_to_2dp():
    fee_repo = Mock()
    risk_repo = Mock()

    fee_repo.list_active.return_value = [_mk_fee("0.10"), _mk_fee("0.025")]

    def risk_side_effect(level, ref):
        mapping = {
            (RiskFactorLevel.city, "10"): [_mk_risk("0.01")],
            (RiskFactorLevel.county, "20"): [_mk_risk("0.005")],
            (RiskFactorLevel.country, "30"): [_mk_risk("-0.0025")],
            (RiskFactorLevel.building_type, "residential"): [_mk_risk("0.02")],
        }
        return mapping.get((level, ref), [])

    risk_repo.find_by_level_and_reference.side_effect = risk_side_effect

    svc = PolicyCalculationService(fee_repo=fee_repo, risk_repo=risk_repo)
    building = _mk_building_full()
    at = date(2026, 2, 8)

    res = svc.calculate(
        base_premium=Decimal("123.45"), building=building, at_date=at
    )

    assert res.total_percentage == Decimal("0.1575")
    assert res.final_premium == Decimal("142.89")

    fee_repo.list_active.assert_called_once_with(at_date=at)

    risk_repo.find_by_level_and_reference.assert_has_calls(
        [
            call(RiskFactorLevel.city, "10"),
            call(RiskFactorLevel.county, "20"),
            call(RiskFactorLevel.country, "30"),
            call(RiskFactorLevel.building_type, "residential"),
        ],
        any_order=False,
    )


def test_calculate_when_building_city_is_none_skips_county_and_country():
    fee_repo = Mock()
    risk_repo = Mock()

    fee_repo.list_active.return_value = []
    risk_repo.find_by_level_and_reference.return_value = []

    svc = PolicyCalculationService(fee_repo=fee_repo, risk_repo=risk_repo)
    building = _mk_building_no_city()
    at = date(2026, 2, 8)

    svc.calculate(
        base_premium=Decimal("100.00"), building=building, at_date=at
    )

    risk_repo.find_by_level_and_reference.assert_has_calls(
        [
            call(RiskFactorLevel.city, "10"),
            call(RiskFactorLevel.building_type, "residential"),
        ],
        any_order=False,
    )

    for args in risk_repo.find_by_level_and_reference.call_args_list:
        assert args.args[0] not in (
            RiskFactorLevel.county,
            RiskFactorLevel.country,
        )
