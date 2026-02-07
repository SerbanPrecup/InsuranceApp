from flask import g, request
from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.currency_schemas import (
    CurrencyCreateSchema,
    CurrencyUpdateSchema,
    PlainCurrencySchema,
)
from app.services.currency_service import CurrencyService

blp = Blueprint(
    "admin_currency",
    __name__,
    url_prefix="/api/admin",
    description="Admin - Currencies endpoints",
)


@blp.route("/currencies")
class CurrenciesCollection(MethodView):
    @blp.response(200, PlainCurrencySchema(many=True))
    def get(self):
        page = request.args.get("page", default=1, type=int)
        page_size = request.args.get("page_size", default=20, type=int)

        service = CurrencyService(db.session)
        items, total = service.list_currencies(
            page=page,
            page_size=page_size,
        )

        g._pagination_headers = {
            "X-Total-Count": str(total),
            "X-Page": str(page),
            "X-Page-Size": str(page_size),
        }

        return items

    @blp.arguments(CurrencyCreateSchema)
    @blp.response(201, PlainCurrencySchema)
    def post(self, payload):
        service = CurrencyService(db.session)
        return service.create_currency(payload)


@blp.route("/currencies/<int:currency_id>")
class CurrencyItem(MethodView):
    @blp.response(200, PlainCurrencySchema)
    def get(self, currency_id: int):
        service = CurrencyService(db.session)
        return service.get_currency_by_id(currency_id)

    @blp.arguments(CurrencyUpdateSchema)
    @blp.response(200, PlainCurrencySchema)
    def put(self, payload, currency_id: int):
        service = CurrencyService(db.session)
        return service.update_currency(currency_id, payload)


@blp.route("/currencies/<int:currency_id>/activate")
class CurrencyItemActivate(MethodView):
    @blp.response(200, PlainCurrencySchema)
    def post(self, currency_id: int):
        service = CurrencyService(db.session)
        return service.activate_currency(currency_id)


@blp.route("/currencies/<int:currency_id>/deactivate")
class CurrencyItemDeactivate(MethodView):
    @blp.response(200, PlainCurrencySchema)
    def post(self, currency_id: int):
        service = CurrencyService(db.session)
        return service.deactivate_currency(currency_id)


@blp.route("/currencies/active")
class CurrencyActiveList(MethodView):
    @blp.response(200, PlainCurrencySchema(many=True))
    def get(self):
        service = CurrencyService(db.session)
        return service.list_active_currencies()
