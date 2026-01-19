import logging
from typing import Union

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.scoping import scoped_session

from app.models import CityModel, CountryModel, CountyModel
from app.services.errors import NotFoundError

logger = logging.getLogger(__name__)


class GeographyService:
    def __init__(self, session: Union[Session, scoped_session]):
        self.session = session

    def list_countries(self):
        logger.debug("Listing countries")
        stmt = select(CountryModel).order_by(CountryModel.name.asc())
        items = self.session.execute(stmt).scalars().all()
        logger.info("List countries completed", extra={"count": len(items)})
        return list(items)

    def list_counties_by_country(self, country_id: int):
        logger.debug("Listing counties by country", extra={"country_id": country_id})

        country = self.session.get(CountryModel, country_id)
        if not country:
            logger.warning(
                "Country not found when listing counties",
                extra={"country_id": country_id},
            )
            raise NotFoundError("country", country_id)

        stmt = (
            select(CountyModel)
            .where(CountyModel.country_id == country_id)
            .order_by(CountyModel.name.asc())
        )
        items = self.session.execute(stmt).scalars().all()
        logger.info(
            "List counties completed",
            extra={"country_id": country_id, "count": len(items)},
        )
        return list(items)

    def list_cities_by_county(self, county_id: int):
        logger.debug("Listing cities by county", extra={"county_id": county_id})

        county = self.session.get(CountyModel, county_id)
        if not county:
            logger.warning(
                "County not found when listing cities", extra={"county_id": county_id}
            )
            raise NotFoundError("county", county_id)

        stmt = (
            select(CityModel)
            .where(CityModel.county_id == county_id)
            .order_by(CityModel.name.asc())
        )
        items = self.session.execute(stmt).scalars().all()
        logger.info(
            "List cities completed",
            extra={"county_id": county_id, "count": len(items)},
        )
        return list(items)
