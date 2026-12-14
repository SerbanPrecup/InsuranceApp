from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.fee_configuration_schemas import (
    ActiveFeesQuerySchema,
    FeeConfigurationCreateSchema,
    FeeConfigurationUpdateSchema,
    PlainFeeConfigurationSchema,
)
from app.schemas.pagination_schemas import PaginationQuerySchema
from app.services.fee_configuration_service import FeeConfigurationService
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "admin_fee_configuration",
    __name__,
    url_prefix="/api/admin",
    description="Admin - Fee configurations endpoints",
)


@blp.route("/fees")
class FeesCollection(MethodView):
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, PlainFeeConfigurationSchema(many=True))
    def get(self, args):
        service = FeeConfigurationService(db.session)
        items, total = service.list_fee_configurations(**args)
        set_pagination_headers(total=total, **args)
        return items

    @blp.arguments(FeeConfigurationCreateSchema)
    @blp.response(201, PlainFeeConfigurationSchema)
    def post(self, data):
        service = FeeConfigurationService(db.session)
        return service.create_fee_configuration(data)


@blp.route("/fees/<int:cfg_id>")
class FeeConfigurationItem(MethodView):
    @blp.response(200, PlainFeeConfigurationSchema)
    def get(self, cfg_id: int):
        service = FeeConfigurationService(db.session)
        return service.get_fee_configuration_by_id(cfg_id)

    @blp.arguments(FeeConfigurationUpdateSchema)
    @blp.response(200, PlainFeeConfigurationSchema)
    def put(self, data, cfg_id: int):
        service = FeeConfigurationService(db.session)
        return service.update_fee_configuration(cfg_id, data)


@blp.route("/fees/active")
class FeesActive(MethodView):
    @blp.arguments(ActiveFeesQuerySchema, location="query")
    @blp.response(200, PlainFeeConfigurationSchema(many=True))
    def get(self, args):
        service = FeeConfigurationService(db.session)
        return service.list_active_fee_configurations(at_date=args["at_date"])


@blp.route("/fees/<int:cfg_id>/activate")
class FeeActivate(MethodView):
    @blp.response(200, PlainFeeConfigurationSchema)
    def post(self, cfg_id: int):
        service = FeeConfigurationService(db.session)
        return service.activate_fee_configuration(cfg_id)


@blp.route("/fees/<int:cfg_id>/deactivate")
class FeeDeactivate(MethodView):
    @blp.response(200, PlainFeeConfigurationSchema)
    def post(self, cfg_id: int):
        service = FeeConfigurationService(db.session)
        return service.deactivate_fee_configuration(cfg_id)
