from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.broker_schemas import (
    PlainBrokerSchema,
    BrokerSchema,
    BrokerCreateSchema,
    BrokerUpdateSchema,
)
from app.schemas.pagination_schemas import PaginationQuerySchema
from app.services.broker_service import BrokerService
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "admin_broker",
    __name__,
    url_prefix="/api/admin",
    description="Admin - Brokers endpoints",
)


@blp.route("/brokers")
class BrokersCollection(MethodView):
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, PlainBrokerSchema(many=True))
    def get(self, args):
        service = BrokerService(db.session)
        items, total = service.list_brokers(**args)
        set_pagination_headers(total=total, **args)
        return items

    @blp.arguments(BrokerCreateSchema)
    @blp.response(201, PlainBrokerSchema)
    def post(self, payload):
        service = BrokerService(db.session)
        return service.create_broker(payload)


@blp.route("/brokers/<int:broker_id>")
class BrokerItem(MethodView):
    @blp.response(200, BrokerSchema)
    def get(self, broker_id: int):
        service = BrokerService(db.session)
        return service.get_broker_by_id(broker_id)

    @blp.arguments(BrokerUpdateSchema)
    @blp.response(200, PlainBrokerSchema)
    def put(self, payload, broker_id: int):
        service = BrokerService(db.session)
        return service.update_broker(broker_id, payload)


@blp.route("/brokers/<int:broker_id>/activate")
class BrokerItemActivate(MethodView):
    @blp.response(200, BrokerSchema)
    def post(self, broker_id: int):
        service = BrokerService(db.session)
        return service.activate(broker_id)


@blp.route("/brokers/<int:broker_id>/deactivate")
class BrokerItemDeactivate(MethodView):
    @blp.response(200, BrokerSchema)
    def post(self, broker_id: int):
        service = BrokerService(db.session)
        return service.deactivate(broker_id)
