import logging
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models import (
    CountryModel,
    CountyModel,
    CityModel,
)

logger = logging.getLogger(__name__)


class GeographyRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_countries_paginated(
        self, limit: int, offset: int
    ) -> tuple[list[CountryModel], int]:
        base = select(CountryModel)

        total = self.session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()

        items = (
            self.session.execute(base.limit(limit).offset(offset))
            .scalars()
            .all()
        )

        return list(items), int(total)

    def get_country(self, country_id: int) -> CountryModel | None:
        return self.session.get(CountryModel, country_id)

    def country_exists(self, country_id: int) -> bool:
        return self.get_country(country_id) is not None

    def list_counties_for_country_paginated(
        self, country_id: int, limit: int, offset: int
    ) -> tuple[list[CountyModel], int]:
        base = select(CountyModel).where(CountyModel.country_id == country_id)

        total = self.session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()

        items = (
            self.session.execute(base.limit(limit).offset(offset))
            .scalars()
            .all()
        )

        return list(items), int(total)

    def get_county(self, county_id: int) -> CountyModel | None:
        return self.session.get(CountyModel, county_id)

    def county_exists(self, county_id: int) -> bool:
        return self.get_county(county_id) is not None

    def list_cities_for_county_paginated(
        self, county_id: int, limit: int, offset: int
    ) -> tuple[list[CityModel], int]:
        base = select(CityModel).where(CityModel.county_id == county_id)

        total = self.session.execute(
            select(func.count()).select_from(base.subquery())
        ).scalar_one()

        items = (
            self.session.execute(base.limit(limit).offset(offset))
            .scalars()
            .all()
        )

        return list(items), int(total)

    def get_city(self, city_id: int) -> CityModel | None:
        return self.session.get(CityModel, city_id)

    def city_exists(self, city_id: int) -> bool:
        return self.get_city(city_id) is not None
