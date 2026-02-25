from marshmallow import Schema, fields, validate, pre_load
from app.schemas.normalizers import (
    apply_normalization_rules,
    normalize_str_field,
)

RISK_FACTOR_LEVEL = ["country", "county", "city", "building_type"]

RISK_FACTOR_NORMALIZATION_RULES = {
    "level": (normalize_str_field, lambda v: v.strip().lower()),
    "reference_id": (normalize_str_field, lambda v: v.strip()),
}


class PlainRiskFactorConfigurationSchema(Schema):
    id = fields.Int(dump_only=True)

    level = fields.Function(lambda obj: obj.level.value, dump_only=True)

    reference_id = fields.Str(dump_only=True)

    adjustment_percentage = fields.Decimal(
        as_string=True,
        dump_only=True,
    )

    is_active = fields.Bool(dump_only=True)


class RiskFactorConfigurationCreateSchema(Schema):
    level = fields.Str(
        required=True, validate=validate.OneOf(RISK_FACTOR_LEVEL)
    )

    reference_id = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )

    adjustment_percentage = fields.Decimal(
        required=True,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    is_active = fields.Bool(load_default=True)

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(data, RISK_FACTOR_NORMALIZATION_RULES)


class RiskFactorConfigurationUpdateSchema(Schema):
    level = fields.Str(
        required=False, validate=validate.OneOf(RISK_FACTOR_LEVEL)
    )

    reference_id = fields.Str(
        required=False,
        validate=validate.Length(min=1, max=100),
    )

    adjustment_percentage = fields.Decimal(
        required=False,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    is_active = fields.Bool(required=False)

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(data, RISK_FACTOR_NORMALIZATION_RULES)
