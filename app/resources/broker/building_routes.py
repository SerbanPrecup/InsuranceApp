from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.building_schemas import (
    BuildingCreateSchema,
    BuildingSchema,
    BuildingUpdateSchema,
    PlainBuildingSchema,
)
from app.schemas.pagination_schemas import PaginationQuerySchema
from app.services.building_service import BuildingService
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "broker_buildings",
    __name__,
    url_prefix="/api/brokers",
    description="Broker - Buildings endpoints",
)


@blp.route("/clients/<int:client_id>/buildings")
class ClientBuildingsCollection(MethodView):
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, PlainBuildingSchema(many=True))
    def get(self, args, client_id: int):
        service = BuildingService(db.session)
        items, total = service.list_client_buildings(
            client_id=client_id, **args
        )
        set_pagination_headers(total=total, **args)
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
        return service.update_building(building_id, payload)

    @blp.response(204)
    @blp.alt_response(409, description="The building has policies.")
    def delete(self, building_id: int):
        """Delete a building that has no policies."""
        BuildingService(db.session).delete_building(building_id)
