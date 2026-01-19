from typing import Union
from sqlalchemy.orm import Session
from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.orm.scoping import scoped_session
from app.models import CountryModel, CountyModel, CityModel
from app.services.errors import NotFoundError
class GeographyService:
    def __init__(self, session: Union[Session, scoped_session]):
        self.session = session

    def list_countries(self):
        stmt = select(CountryModel).order_by(CountryModel.name.asc())
        return list(self.session.execute(stmt).scalars().all())
    
    def list_counties_by_country(self, country_id: int):
        country = self.session.get(CountryModel, country_id)
        if not country:
            raise NotFoundError("country", country_id)
        
        stmt = (
            select(CountyModel)
            .where(CountyModel.country_id == country_id)
            .order_by(CountyModel.name.asc())
        )
        return list(self.session.execute(stmt).scalars().all())

    def list_cities_by_county(self, county_id: int):
        county = self.session.get(CountryModel, county_id)
        if not county:
            raise NotFoundError("county", county_id)
        
        stmt = (
            select(CityModel)
            .where(CityModel.county_id == county_id)
            .order_by(CityModel.name.asc())
        )
        return list(self.session.execute(stmt).scalars().all())