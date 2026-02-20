from __future__ import annotations

from flask.views import MethodView
from flask_smorest import Blueprint

from app import db
from app.schemas.report_schemas import ReportQuerySchema, ReportRowSchema
from app.services.report_service import ReportService
from app.services.policy_expiration_sync_service import (
    PolicyExpirationSyncService,
)
from app.repositories.report_repository import ReportGroupBy

blp = Blueprint(
    "admin_reports",
    __name__,
    url_prefix="/api/admin/reports",
    description="Admin reports",
)


@blp.route("/policies/by-country")
class PoliciesReportByCountry(MethodView):
    @blp.arguments(ReportQuerySchema, location="query")
    @blp.response(200, ReportRowSchema(many=True))
    def get(self, args):
        PolicyExpirationSyncService(db.session).ensure_daily_expiration()

        service = ReportService(db.session)

        rows = service.policy_report(
            group_by=ReportGroupBy.country,
            date_from=args["date_from"],
            date_to=args["date_to"],
            status=args.get("status"),
            currency_code=args.get("currency"),
            building_type=args.get("building_type"),
        )
        return rows


@blp.route("/policies/by-county")
class PoliciesReportByCounty(MethodView):
    @blp.arguments(ReportQuerySchema, location="query")
    @blp.response(200, ReportRowSchema(many=True))
    def get(self, args):
        PolicyExpirationSyncService(db.session).ensure_daily_expiration()

        service = ReportService(db.session)

        rows = service.policy_report(
            group_by=ReportGroupBy.county,
            date_from=args["date_from"],
            date_to=args["date_to"],
            status=args.get("status"),
            currency_code=args.get("currency"),
            building_type=args.get("building_type"),
        )
        return rows


@blp.route("/policies/by-city")
class PoliciesReportByCity(MethodView):
    @blp.arguments(ReportQuerySchema, location="query")
    @blp.response(200, ReportRowSchema(many=True))
    def get(self, args):
        PolicyExpirationSyncService(db.session).ensure_daily_expiration()

        service = ReportService(db.session)

        rows = service.policy_report(
            group_by=ReportGroupBy.city,
            date_from=args["date_from"],
            date_to=args["date_to"],
            status=args.get("status"),
            currency_code=args.get("currency"),
            building_type=args.get("building_type"),
        )
        return rows


@blp.route("/policies/by-broker")
class PoliciesReportByBroker(MethodView):
    @blp.arguments(ReportQuerySchema, location="query")
    @blp.response(200, ReportRowSchema(many=True))
    def get(self, args):
        PolicyExpirationSyncService(db.session).ensure_daily_expiration()

        service = ReportService(db.session)

        rows = service.policy_report(
            group_by=ReportGroupBy.broker,
            date_from=args["date_from"],
            date_to=args["date_to"],
            status=args.get("status"),
            currency_code=args.get("currency"),
            building_type=args.get("building_type"),
        )
        return rows
