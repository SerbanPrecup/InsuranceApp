import logging
from typing import Union

from sqlalchemy import select, func
from sqlalchemy.orm import Session
from sqlalchemy.orm.scoping import scoped_session

from app.models import CityModel, CountryModel, CountyModel
from app.services.errors import NotFoundError, ValidationError


logger = logging.getLogger(__name__)

PAGE_MIN_ERROR = "page must be >= 1"
PAGE_SIZE_RANGE_ERROR = "page_size must be between 1 and 200"


class GeographyService:
    def __init__(self, session: Union[Session, scoped_session]):
        self.session = session

    def list_countries(self, page: int = 1, page_size: int = 100):
        if page < 1:
            raise ValidationError(PAGE_MIN_ERROR)
        if page_size < 1 or page_size > 200:
            raise ValidationError(PAGE_SIZE_RANGE_ERROR)
        logger.debug("Listing countries", extra={"page": page, "page_size": page_size})
        count_stmt = select(func.count()).select_from(CountryModel)
        total = self.session.execute(count_stmt).scalar_one()
        stmt = (
            select(CountryModel)
            .order_by(CountryModel.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = self.session.execute(stmt).scalars().all()
        logger.info(
            "List countries completed", extra={"count": len(items), "page": page}
        )
        return items, total

    def list_counties_by_country(
        self, country_id: int, page: int = 1, page_size: int = 100
    ):
        logger.debug(
            "Listing counties by country",
            extra={"country_id": country_id, "page": page, "page_size": page_size},
        )

        country = self.session.get(CountryModel, country_id)
        if not country:
            logger.warning(
                "Country not found when listing counties",
                extra={"country_id": country_id},
            )
            raise NotFoundError("country", country_id)

        if page < 1:
            raise ValidationError(PAGE_MIN_ERROR)
        if page_size < 1 or page_size > 200:
            raise ValidationError(PAGE_SIZE_RANGE_ERROR)

        count_stmt = (
            select(func.count())
            .select_from(CountyModel)
            .where(CountyModel.country_id == country_id)
        )
        total = self.session.execute(count_stmt).scalar_one()
        stmt = (
            select(CountyModel)
            .where(CountyModel.country_id == country_id)
            .order_by(CountyModel.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = self.session.execute(stmt).scalars().all()
        logger.info(
            "List counties completed",
            extra={"country_id": country_id, "count": len(items), "page": page},
        )
        return items, total

    def list_cities_by_county(
        self, county_id: int, page: int = 1, page_size: int = 100
    ):
        logger.debug(
            "Listing cities by county",
            extra={"county_id": county_id, "page": page, "page_size": page_size},
        )

        county = self.session.get(CountyModel, county_id)
        if not county:
            logger.warning(
                "County not found when listing cities", extra={"county_id": county_id}
            )
            raise NotFoundError("county", county_id)

        if page < 1:
            raise ValidationError(PAGE_MIN_ERROR)
        if page_size < 1 or page_size > 200:
            raise ValidationError(PAGE_SIZE_RANGE_ERROR)

        count_stmt = (
            select(func.count())
            .select_from(CityModel)
            .where(CityModel.county_id == county_id)
        )
        total = self.session.execute(count_stmt).scalar_one()
        stmt = (
            select(CityModel)
            .where(CityModel.county_id == county_id)
            .order_by(CityModel.name.asc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        items = self.session.execute(stmt).scalars().all()
        logger.info(
            "List cities completed",
            extra={"county_id": county_id, "count": len(items), "page": page},
        )
        return items, total
