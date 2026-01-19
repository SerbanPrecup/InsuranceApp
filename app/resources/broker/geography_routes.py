from flask_smorest import Blueprint

from app.extensions import db
from app.schemas import PlainCitySchema, PlainCountrySchema, PlainCountySchema
from app.services import GeographyService

blp = Blueprint(
    "broker_geography",
    "broker_geography",
    url_prefix="/api/brokers",
    description="Broker geography endpoints",
)


@blp.route("/countries", methods=["GET"])
@blp.response(200, PlainCountrySchema(many=True))
def get_countries():
    service = GeographyService(db.session)
    return service.list_countries()


@blp.route("/countries/<int:country_id>/counties", methods=["GET"])
@blp.response(200, PlainCountySchema(many=True))
def get_counties(country_id: int):
    service = GeographyService(db.session)
    return service.list_counties_by_country(country_id=country_id)


@blp.route("/counties/<int:county_id>/cities", methods=["GET"])
@blp.response(200, PlainCitySchema(many=True))
def get_cities(county_id: int):
    service = GeographyService(db.session)
    return service.list_cities_by_county(county_id=county_id)
