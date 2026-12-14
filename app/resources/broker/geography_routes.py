from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.geography_schemas import (
    CityLocationSchema,
    CountyLocationSchema,
    PlainCitySchema,
    PlainCountrySchema,
    PlainCountySchema,
)
from app.schemas.pagination_schemas import GeographyPaginationQuerySchema
from app.services.geography_service import GeographyService
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "broker_geography",
    __name__,
    url_prefix="/api/brokers",
    description="Broker geography endpoints",
)


@blp.route("/countries", methods=["GET"])
@blp.arguments(GeographyPaginationQuerySchema, location="query")
@blp.response(200, PlainCountrySchema(many=True))
def get_countries(args):
    service = GeographyService(db.session)
    items, total = service.list_countries(**args)
    set_pagination_headers(total=total, **args)
    return items


@blp.route("/countries/<int:country_id>/counties", methods=["GET"])
@blp.arguments(GeographyPaginationQuerySchema, location="query")
@blp.response(200, PlainCountySchema(many=True))
def get_counties(args, country_id: int):
    service = GeographyService(db.session)
    items, total = service.list_counties_by_country(
        country_id=country_id, **args
    )
    set_pagination_headers(total=total, **args)
    return items


@blp.route("/counties/<int:county_id>/cities", methods=["GET"])
@blp.arguments(GeographyPaginationQuerySchema, location="query")
@blp.response(200, PlainCitySchema(many=True))
def get_cities(args, county_id: int):
    service = GeographyService(db.session)
    items, total = service.list_cities_by_county(county_id=county_id, **args)
    set_pagination_headers(total=total, **args)
    return items


@blp.route("/counties/<int:county_id>", methods=["GET"])
@blp.response(200, CountyLocationSchema)
def get_county(county_id: int):
    return GeographyService(db.session).get_county(county_id)


@blp.route("/cities/<int:city_id>", methods=["GET"])
@blp.response(200, CityLocationSchema)
def get_city(city_id: int):
    return GeographyService(db.session).get_city(city_id)
