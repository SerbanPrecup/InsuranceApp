from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.risk_factor_configuration_schemas import (
    PlainRiskFactorConfigurationSchema,
    RiskFactorConfigurationCreateSchema,
    RiskFactorConfigurationUpdateSchema,
)
from app.schemas.pagination_schemas import PaginationQuerySchema
from app.services.risk_factor_configuration_service import (
    RiskFactorConfigurationService,
)
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "admin_risk_factor_configuration",
    __name__,
    url_prefix="/api/admin",
    description="Admin - Risk factor configurations endpoints",
)


@blp.route("/risk-factors")
class RiskFactorsCollection(MethodView):
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, PlainRiskFactorConfigurationSchema(many=True))
    def get(self, args):
        page, page_size = args["page"], args["page_size"]
        service = RiskFactorConfigurationService(db.session)
        items, total = service.list_risk_factors(
            limit=page_size,
            offset=(page - 1) * page_size,
        )
        set_pagination_headers(total=total, page=page, page_size=page_size)
        return items

    @blp.arguments(RiskFactorConfigurationCreateSchema)
    @blp.response(201, PlainRiskFactorConfigurationSchema)
    def post(self, data):
        service = RiskFactorConfigurationService(db.session)
        return service.create_risk_factor(data)


@blp.route("/risk-factors/<int:cfg_id>")
class RiskFactorItem(MethodView):
    @blp.response(200, PlainRiskFactorConfigurationSchema)
    def get(self, cfg_id: int):
        service = RiskFactorConfigurationService(db.session)
        return service.get_risk_factor(cfg_id)

    @blp.arguments(RiskFactorConfigurationUpdateSchema)
    @blp.response(200, PlainRiskFactorConfigurationSchema)
    def put(self, data, cfg_id: int):
        service = RiskFactorConfigurationService(db.session)
        return service.update_risk_factor(cfg_id, data)


@blp.route("/risk-factors/<int:cfg_id>/activate")
class RiskFactorActivate(MethodView):
    @blp.response(200, PlainRiskFactorConfigurationSchema)
    def post(self, cfg_id: int):
        service = RiskFactorConfigurationService(db.session)
        return service.activate_risk_factor(cfg_id)


@blp.route("/risk-factors/<int:cfg_id>/deactivate")
class RiskFactorDeactivate(MethodView):
    @blp.response(200, PlainRiskFactorConfigurationSchema)
    def post(self, cfg_id: int):
        service = RiskFactorConfigurationService(db.session)
        return service.deactivate_risk_factor(cfg_id)
