from flask import g, request
from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.client_schemas import (
    ClientCreateSchema,
    ClientSchema,
    ClientUpdateSchema,
    PlainClientSchema,
)
from app.services.client_service import ClientService

blp = Blueprint(
    "broker_clients",
    __name__,
    url_prefix="/api/brokers",
    description="Broker - Clients endpoints",
)


@blp.route("/clients")
class ClientsCollection(MethodView):
    @blp.response(200, PlainClientSchema(many=True))
    def get(self):
        name = request.args.get("name")
        identifier = request.args.get("identifier")
        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("page_size", default=20, type=int)

        service = ClientService(db.session)
        items, total = service.search_clients(
            name=name,
            identifier=identifier,
            page=page,
            page_size=page_size,
        )

        g._pagination_headers = {
            "X-Total-Count": str(total),
            "X-Page": str(page),
            "X-Page-Size": str(page_size),
        }
        return items

    @blp.arguments(ClientCreateSchema)
    @blp.response(201, PlainClientSchema)
    def post(self, payload):
        service = ClientService(db.session)
        return service.create_client(payload)


@blp.route("/clients/<int:client_id>")
class ClientItem(MethodView):
    @blp.response(200, ClientSchema)
    def get(self, client_id: int):
        service = ClientService(db.session)
        return service.get_client_by_id(client_id)

    @blp.arguments(ClientUpdateSchema)
    @blp.response(200, PlainClientSchema)
    def put(self, payload, client_id: int):
        service = ClientService(db.session)
        return service.update_client(client_id, payload)
