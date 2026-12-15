from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.client_schemas import (
    ClientCreateSchema,
    ClientSchema,
    ClientSearchQuerySchema,
    ClientUpdateSchema,
    PlainClientSchema,
)
from app.services.client_service import ClientService
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "broker_clients",
    __name__,
    url_prefix="/api/brokers",
    description="Broker - Clients endpoints",
)


@blp.route("/clients")
class ClientsCollection(MethodView):
    @blp.arguments(ClientSearchQuerySchema, location="query")
    @blp.response(200, PlainClientSchema(many=True))
    def get(self, args):
        service = ClientService(db.session)
        items, total = service.search_clients(**args)
        set_pagination_headers(
            total=total, page=args["page"], page_size=args["page_size"]
        )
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

    @blp.response(204)
    @blp.alt_response(409, description="The client has policies.")
    def delete(self, client_id: int):
        """Delete a client and its buildings, if it has no policies."""
        ClientService(db.session).delete_client(client_id)
