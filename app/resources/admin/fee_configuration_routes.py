from datetime import datetime
from flask import g, request
from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.fee_configuration_schemas import (
    FeeConfigurationCreateSchema,
    FeeConfigurationUpdateSchema,
    PlainFeeConfigurationSchema,
)
from app.services.fee_configuration_service import FeeConfigurationService

blp = Blueprint(
    "admin_fee_configuration",
    __name__,
    url_prefix="/api/admin",
    description="Admin - Fee configurations endpoints",
)


@blp.route("/fees")
class FeesCollection(MethodView):
    @blp.response(200, PlainFeeConfigurationSchema(many=True))
    def get(self):
        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("page_size", default=20, type=int)

        service = FeeConfigurationService(db.session)
        items, total = service.list_fee_configurations(
            page=page, page_size=page_size
        )

        g._pagination_headers = {
            "X-Total-Count": str(total),
            "X-Page": str(page),
            "X-Page-Size": str(page_size),
        }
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
    @blp.response(200, PlainFeeConfigurationSchema(many=True))
    def get(self):
        at_date_str = request.args.get("at_date")
        at_date = None
        if at_date_str:
            at_date = datetime.strptime(at_date_str, "%Y-%m-%d").date()

        service = FeeConfigurationService(db.session)
        return service.list_active_fee_configurations(at_date=at_date)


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
