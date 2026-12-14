import logging
from sqlalchemy.orm import Session

from app.repositories.geography_repository import GeographyRepository
from app.services.base import to_limit_offset
from app.services.errors import NotFoundError

logger = logging.getLogger(__name__)


class GeographyService:
    def __init__(
        self, session: Session, repo: GeographyRepository | None = None
    ):
        self.session = session
        self.repo = repo or GeographyRepository(session)

    def list_countries(self, *, page: int = 1, page_size: int = 100):
        limit, offset = to_limit_offset(page, page_size)
        return self.repo.list_countries_paginated(limit, offset)

    def list_counties_by_country(
        self, *, country_id: int, page: int = 1, page_size: int = 100
    ):
        limit, offset = to_limit_offset(page, page_size)

        if not self.repo.get_country(country_id):
            raise NotFoundError("Country", country_id)

        return self.repo.list_counties_for_country_paginated(
            country_id, limit, offset
        )

    def list_cities_by_county(
        self, *, county_id: int, page: int = 1, page_size: int = 100
    ):
        limit, offset = to_limit_offset(page, page_size)

        if not self.repo.get_county(county_id):
            raise NotFoundError("County", county_id)

        return self.repo.list_cities_for_county_paginated(
            county_id, limit, offset
        )

    def get_city(self, city_id: int):
        city = self.repo.get_city(city_id)
        if not city:
            raise NotFoundError("City", city_id)
        return city

    def get_county(self, county_id: int):
        county = self.repo.get_county(county_id)
        if not county:
            raise NotFoundError("County", county_id)
        return county
