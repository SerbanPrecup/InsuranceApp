from flask import g, request
from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.building_schemas import (
    BuildingCreateSchema,
    BuildingSchema,
    BuildingUpdateSchema,
    PlainBuildingSchema,
)
from app.services.building_service import BuildingService

blp = Blueprint(
    "broker_buildings",
    __name__,
    url_prefix="/api/brokers",
    description="Broker - Buildings endpoints",
)


@blp.route("/clients/<int:client_id>/buildings")
class ClientBuildingsCollection(MethodView):
    @blp.response(200, PlainBuildingSchema(many=True))
    def get(self, client_id: int):
        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("page_size", default=20, type=int)

        service = BuildingService(db.session)
        items, total = service.list_client_buildings(
            client_id=client_id, page=page, page_size=page_size
        )

        g._pagination_headers = {
            "X-Total-Count": str(total),
            "X-Page": str(page),
            "X-Page-Size": str(page_size),
        }
        return items

    @blp.arguments(BuildingCreateSchema)
    @blp.response(201, BuildingSchema)
    def post(self, payload, client_id: int):
        service = BuildingService(db.session)
        return service.create_building_for_client(client_id, payload)


@blp.route("/buildings/<int:building_id>")
class BuildingItem(MethodView):
    @blp.response(200, BuildingSchema)
    def get(self, building_id: int):
        service = BuildingService(db.session)
        return service.get_building_by_id(building_id)

    @blp.arguments(BuildingUpdateSchema)
    @blp.response(200, BuildingSchema)
    def put(self, payload, building_id: int):
        service = BuildingService(db.session)
        b = service.update_building(building_id, payload)
        return b
