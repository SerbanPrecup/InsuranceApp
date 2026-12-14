from __future__ import annotations

from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.report_schemas import ReportQuerySchema, ReportRowSchema
from app.services.report_service import ReportService
from app.repositories.report_repository import ReportGroupBy

blp = Blueprint(
    "admin_reports",
    __name__,
    url_prefix="/api/admin/reports",
    description="Admin reports",
)

GROUPS = ",".join(g.value for g in ReportGroupBy)


@blp.route(f"/policies/by-<any({GROUPS}):group_by>")
class PoliciesReport(MethodView):
    """Policy report grouped by country, county, city or broker."""

    @blp.arguments(ReportQuerySchema, location="query")
    @blp.response(200, ReportRowSchema(many=True))
    def get(self, args, group_by: str):
        return ReportService(db.session).policy_report(
            group_by=ReportGroupBy(group_by),
            date_from=args["date_from"],
            date_to=args["date_to"],
            status=args.get("status"),
            currency_code=args.get("currency"),
            building_type=args.get("building_type"),
        )
