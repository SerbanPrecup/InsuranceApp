from sqlalchemy import select
from app.models import CountryModel, CountyModel, CityModel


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
            (CountyModel.name == "TestCounty") & (CountyModel.country_id == country.id)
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
):
    return {
        "city_id": city_id,
        "street": street,
        "number": number,
        "building_type": building_type,
        "insured_value": insured_value,
    }
