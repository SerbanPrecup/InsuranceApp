from flask import request, g
from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.policy_schemas import (
    PlainPolicySchema,
    PolicySchema,
    PolicyCreateSchema,
    PolicyCancelSchema,
    PolicyPreviewSchema,
)
from app.services.policy_expiration_sync_service import (
    PolicyExpirationSyncService,
)
from app.services.policy_service import PolicyService

blp = Blueprint(
    "broker_policies",
    __name__,
    url_prefix="/api/brokers",
    description="Broker - Policies endpoints",
)


@blp.route("/policies")
class PoliciesCollection(MethodView):
    @blp.response(200, PlainPolicySchema(many=True))
    def get(self):
        PolicyExpirationSyncService(db.session).ensure_daily_expiration()

        client_id = request.args.get("clientId", type=int)
        broker_id = request.args.get("brokerId", type=int)
        status = request.args.get("status", type=str)

        start_date = request.args.get("startDate")
        end_date = request.args.get("endDate")

        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("pageSize", default=20, type=int)

        service = PolicyService(db.session)
        items, total = service.list_policies(
            client_id=client_id,
            broker_id=broker_id,
            status=status,
            start_date=start_date,
            end_date=end_date,
            page=page,
            page_size=page_size,
        )

        g._pagination_headers = {
            "X-Total-Count": str(total),
            "X-Page": str(page),
            "X-Page-Size": str(page_size),
        }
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
