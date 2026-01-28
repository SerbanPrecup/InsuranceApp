import pytest
from unittest.mock import Mock

from app.services.geography_service import GeographyService
from app.services.errors import ValidationError, NotFoundError
from app.repositories.geography_repository import GeographyRepository


def test_list_countries_invalid_page():
    session = Mock()
    repo = Mock(spec=GeographyRepository)
    svc = GeographyService(session, repo=repo)

    with pytest.raises(ValidationError):
        svc.list_countries(page=0)
    with pytest.raises(ValidationError):
        svc.list_countries(page_size=0)
    with pytest.raises(ValidationError):
        svc.list_countries(page_size=201)


def test_list_counties_country_not_found():
    session = Mock()
    repo = Mock(spec=GeographyRepository)
    repo.get_country.return_value = None
    svc = GeographyService(session, repo=repo)

    with pytest.raises(NotFoundError):
        svc.list_counties_by_country(country_id=123)


def test_list_cities_county_not_found():
    session = Mock()
    repo = Mock(spec=GeographyRepository)
    repo.get_county.return_value = None
    svc = GeographyService(session, repo=repo)

    with pytest.raises(NotFoundError):
        svc.list_cities_by_county(county_id=123)
