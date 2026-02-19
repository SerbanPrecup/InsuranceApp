from sqlalchemy import select
from app.models import CountryModel, CountyModel, CityModel
import uuid
from datetime import date, timedelta


def seed_minimal_geo(session):
    country = session.execute(
        select(CountryModel).where(CountryModel.name == "Testland")
    ).scalar_one_or_none()

    if not country:
        country = CountryModel(name="Testland")
        session.add(country)
        session.flush()

    county = session.execute(
        select(CountyModel).where(
            (CountyModel.name == "TestCounty")
            & (CountyModel.country_id == country.id)
        )
    ).scalar_one_or_none()

    if not county:
        county = CountyModel(name="TestCounty", country_id=country.id)
        session.add(county)
        session.flush()

    city = session.execute(
        select(CityModel).where(
            (CityModel.name == "TestCity") & (CityModel.county_id == county.id)
        )
    ).scalar_one_or_none()

    if not city:
        city = CityModel(name="TestCity", county_id=county.id)
        session.add(city)
        session.flush()

    return country, county, city


def client_payload(
    name="Integration User",
    identifier="INT-1",
    email="int@example.test",
    client_type="individual",
):
    return {
        "client_type": client_type,
        "name": name,
        "identifier": identifier,
        "email": email,
    }


def building_payload(
    city_id,
    street="Main St",
    number="10A",
    building_type="residential",
    insured_value="100000",
    risk_indicator="flood_zone",
):
    return {
        "city_id": city_id,
        "street": street,
        "number": number,
        "building_type": building_type,
        "insured_value": insured_value,
        "risk_indicator": risk_indicator,
    }


def uniq(prefix="X", max_len=None):
    s = f"{prefix}-{uuid.uuid4().hex[:8]}"
    return s[:max_len] if max_len else s


def broker_payload(
    broker_code=None,
    name="Test Broker",
    email=None,
    phone="+40700000000",
    commission_percentage=0.01,
):
    return {
        "broker_code": broker_code or uniq("BRK", max_len=20),
        "name": name,
        "email": email or f"{uniq('broker')}@example.test",
        "phone": phone,
        "commission_percentage": commission_percentage,
    }


def currency_payload(
    code="EUR",
    name="Euro",
    exchange_rate_to_base="4.95",
    is_active=True,
):
    return {
        "code": code,
        "name": name,
        "exchange_rate_to_base": exchange_rate_to_base,
        "is_active": is_active,
    }


def fee_payload(
    name=None,
    fee_type="admin_fee",
    percentage="0.10",
    effective_from=None,
    effective_to=None,
    is_active=False,
):
    today = date.today()
    return {
        "name": name or uniq("FEE"),
        "fee_type": fee_type,
        "percentage": percentage,
        "effective_from": str(effective_from or (today - timedelta(days=1))),
        "effective_to": str(effective_to or (today + timedelta(days=30))),
        "is_active": is_active,
    }


def risk_factor_payload(
    level="city",
    reference_id="1",
    adjustment_percentage="0.10",
    is_active=False,
):
    return {
        "level": level,
        "reference_id": str(reference_id),
        "adjustment_percentage": adjustment_percentage,
        "is_active": is_active,
    }
