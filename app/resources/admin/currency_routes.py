from flask.views import MethodView
from flask_smorest import Blueprint

from app.extensions import db
from app.schemas.currency_schemas import (
    CurrencyCreateSchema,
    CurrencyUpdateSchema,
    PlainCurrencySchema,
)
from app.schemas.pagination_schemas import PaginationQuerySchema
from app.services.currency_service import CurrencyService
from app.utils.pagination import set_pagination_headers

blp = Blueprint(
    "admin_currency",
    __name__,
    url_prefix="/api/admin",
    description="Admin - Currencies endpoints",
)


@blp.route("/currencies")
class CurrenciesCollection(MethodView):
    @blp.arguments(PaginationQuerySchema, location="query")
    @blp.response(200, PlainCurrencySchema(many=True))
    def get(self, args):
        service = CurrencyService(db.session)
        items, total = service.list_currencies(**args)
        set_pagination_headers(total=total, **args)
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
