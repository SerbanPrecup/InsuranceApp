from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.policy_schemas import (
    PlainPolicySchema,
    PolicySchema,
    PolicyCreateSchema,
    PolicyCancelSchema,
    PolicyListQuerySchema,
    PolicyPreviewSchema,
)
from app.services.policy_service import PolicyService
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "broker_policies",
    __name__,
    url_prefix="/api/brokers",
    description="Broker - Policies endpoints",
)


@blp.route("/policies")
class PoliciesCollection(MethodView):
    @blp.arguments(PolicyListQuerySchema, location="query")
    @blp.response(200, PlainPolicySchema(many=True))
    def get(self, args):
        service = PolicyService(db.session)
        items, total = service.list_policies(**args)
        set_pagination_headers(
            total=total, page=args["page"], page_size=args["page_size"]
        )
        return items

    @blp.arguments(PolicyCreateSchema)
    @blp.response(201, PlainPolicySchema)
    def post(self, payload):
        service = PolicyService(db.session)
        return service.create_draft(payload)


@blp.route("/policies/preview")
class PolicyPreview(MethodView):
    @blp.arguments(PolicyCreateSchema)
    @blp.response(200, PolicyPreviewSchema)
    def post(self, payload):
        service = PolicyService(db.session)
        return service.preview(payload)


@blp.route("/policies/<int:policy_id>")
class PolicyItem(MethodView):
    @blp.response(200, PolicySchema)
    def get(self, policy_id: int):
        service = PolicyService(db.session)
        return service.get_policy_by_id(policy_id)


@blp.route("/policies/<int:policy_id>/activate")
class PolicyItemActivate(MethodView):
    @blp.response(200, PolicySchema)
    def post(self, policy_id: int):
        service = PolicyService(db.session)
        return service.activate(policy_id)


@blp.route("/policies/<int:policy_id>/cancel")
class PolicyItemCancel(MethodView):
    @blp.arguments(PolicyCancelSchema)
    @blp.response(200, PolicySchema)
    def post(self, payload, policy_id: int):
        service = PolicyService(db.session)
        return service.cancel(policy_id, reason=payload["reason"])
