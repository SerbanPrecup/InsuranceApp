import pytest
from app.services.geography_service import GeographyService
from app.services.errors import ValidationError, NotFoundError


def test_list_countries_invalid_page(db_session):
    svc = GeographyService(db_session)
    with pytest.raises(ValidationError):
        svc.list_countries(page=0)
    with pytest.raises(ValidationError):
        svc.list_countries(page_size=0)
    with pytest.raises(ValidationError):
        svc.list_countries(page_size=201)


def test_list_counties_by_country_not_found(db_session):
    svc = GeographyService(db_session)
    with pytest.raises(NotFoundError):
        svc.list_counties_by_country(99999)


def test_list_counties_by_country_invalid_page(db_session):
    from app.models import CountryModel

    svc = GeographyService(db_session)
    country = CountryModel(name="TestCountry")
    db_session.add(country)
    db_session.flush()
    with pytest.raises(ValidationError):
        svc.list_counties_by_country(country.id, page=0)
    with pytest.raises(ValidationError):
        svc.list_counties_by_country(country.id, page_size=0)
    with pytest.raises(ValidationError):
        svc.list_counties_by_country(country.id, page_size=201)


def test_list_cities_by_county_not_found(db_session):
    svc = GeographyService(db_session)
    with pytest.raises(NotFoundError):
        svc.list_cities_by_county(99999)


def test_list_cities_by_county_invalid_page(db_session):
    from app.models import CountryModel, CountyModel

    svc = GeographyService(db_session)
    country = CountryModel(name="TestCountry2")
    db_session.add(country)
    db_session.flush()
    county = CountyModel(name="TestCounty2", country_id=country.id)
    db_session.add(county)
    db_session.flush()
    with pytest.raises(ValidationError):
        svc.list_cities_by_county(county.id, page=0)
    with pytest.raises(ValidationError):
        svc.list_cities_by_county(county.id, page_size=0)
    with pytest.raises(ValidationError):
        svc.list_cities_by_county(county.id, page_size=201)
