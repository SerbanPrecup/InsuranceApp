from marshmallow import Schema, fields, validate, pre_load
from app.schemas.normalizers import (
    apply_normalization_rules,
    normalize_str_field,
)


CURRENCY_NORMALIZATION_RULES = {
    "code": (normalize_str_field, lambda v: v.strip().upper()),
    "name": (normalize_str_field, lambda v: v.strip()),
}


class PlainCurrencySchema(Schema):
    id = fields.Int(dump_only=True)
    code = fields.Str(
        dump_only=True,
    )
    name = fields.Str(dump_only=True)
    exchange_rate_to_base = fields.Decimal(
        dump_only=True,
        as_string=True,
    )
    is_active = fields.Boolean(dump_only=True)


class CurrencyCreateSchema(Schema):
    code = fields.Str(required=True, validate=validate.Length(min=1, max=10))
    name = fields.Str(required=True, validate=validate.Length(min=1, max=100))
    exchange_rate_to_base = fields.Decimal(
        required=True,
        as_string=True,
        validate=validate.Range(min=0, min_inclusive=False),
    )
    is_active = fields.Boolean(load_default=True)

    @pre_load
    def normalize_currency(self, data, **kwargs):
        return apply_normalization_rules(data, CURRENCY_NORMALIZATION_RULES)


class CurrencyUpdateSchema(Schema):
    code = fields.Str(required=False, validate=validate.Length(min=1, max=10))
    name = fields.Str(required=False, validate=validate.Length(min=1, max=100))
    exchange_rate_to_base = fields.Decimal(
        required=False,
        as_string=True,
        validate=validate.Range(min=0, min_inclusive=False),
    )
    is_active = fields.Boolean(required=False)

    @pre_load
    def normalize_currency(self, data, **kwargs):
        return apply_normalization_rules(data, CURRENCY_NORMALIZATION_RULES)
