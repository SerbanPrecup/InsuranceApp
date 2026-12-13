from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.geography_schemas import (
    CityLocationSchema,
    CountyLocationSchema,
    PlainCitySchema,
    PlainCountrySchema,
    PlainCountySchema,
)
from app.services.geography_service import GeographyService

blp = Blueprint(
    "broker_geography",
    "broker_geography",
    url_prefix="/api/brokers",
    description="Broker geography endpoints",
)


@blp.route("/countries", methods=["GET"])
@blp.response(200, PlainCountrySchema(many=True))
def get_countries():
    from flask import request, g

    page = request.args.get("page", default=1, type=int)
    page_size = request.args.get("page_size", default=100, type=int)
    service = GeographyService(db.session)
    items, total = service.list_countries(page=page, page_size=page_size)
    g._pagination_headers = {
        "X-Total-Count": str(total),
        "X-Page": str(page),
        "X-Page-Size": str(page_size),
    }
    return items


@blp.route("/countries/<int:country_id>/counties", methods=["GET"])
@blp.response(200, PlainCountySchema(many=True))
def get_counties(country_id: int):
    from flask import request, g

    page = request.args.get("page", default=1, type=int)
    page_size = request.args.get("page_size", default=100, type=int)
    service = GeographyService(db.session)
    items, total = service.list_counties_by_country(
        country_id=country_id, page=page, page_size=page_size
    )
    g._pagination_headers = {
        "X-Total-Count": str(total),
        "X-Page": str(page),
        "X-Page-Size": str(page_size),
    }
    return items


@blp.route("/counties/<int:county_id>/cities", methods=["GET"])
@blp.response(200, PlainCitySchema(many=True))
def get_cities(county_id: int):
    from flask import request, g

    page = request.args.get("page", default=1, type=int)
    page_size = request.args.get("page_size", default=100, type=int)
    service = GeographyService(db.session)
    items, total = service.list_cities_by_county(
        county_id=county_id, page=page, page_size=page_size
    )
    g._pagination_headers = {
        "X-Total-Count": str(total),
        "X-Page": str(page),
        "X-Page-Size": str(page_size),
    }
    return items


@blp.route("/counties/<int:county_id>", methods=["GET"])
@blp.response(200, CountyLocationSchema)
def get_county(county_id: int):
    return GeographyService(db.session).get_county(county_id)


@blp.route("/cities/<int:city_id>", methods=["GET"])
@blp.response(200, CityLocationSchema)
def get_city(city_id: int):
    return GeographyService(db.session).get_city(city_id)
