from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    pre_load,
)
from app.schemas.normalizers import (
    apply_normalization_rules,
    normalize_str_field,
)
from app.schemas.validators import validate_date_range, enum_values
from app.models import FeeType

FEE_TYPES = enum_values(FeeType)

FEE_CONFIGURATION_NORMALIZATION_RULES = {
    "name": (normalize_str_field, lambda v: " ".join(v.strip().split())),
    "fee_type": (normalize_str_field, lambda v: v.strip().lower()),
}


class PlainFeeConfigurationSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)

    fee_type = fields.Function(lambda obj: obj.fee_type.value, dump_only=True)

    percentage = fields.Decimal(
        as_string=True,
        dump_only=True,
    )

    effective_from = fields.Date(dump_only=True)
    effective_to = fields.Date(dump_only=True)

    is_active = fields.Boolean(dump_only=True)


class FeeConfigurationCreateSchema(Schema):
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=200),
    )

    fee_type = fields.Str(required=True, validate=validate.OneOf(FEE_TYPES))

    percentage = fields.Decimal(
        required=True,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    effective_from = fields.Date(required=False)
    effective_to = fields.Date(required=False)

    is_active = fields.Boolean(load_default=True)

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(
            data, FEE_CONFIGURATION_NORMALIZATION_RULES
        )

    @validates_schema
    def validate_period(self, data, **kwargs):
        validate_date_range(data, "effective_from", "effective_to")


class FeeConfigurationUpdateSchema(Schema):
    name = fields.Str(
        required=False,
        validate=validate.Length(min=1, max=200),
    )

    fee_type = fields.Str(required=False, validate=validate.OneOf(FEE_TYPES))

    percentage = fields.Decimal(
        required=False,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    effective_from = fields.Date(required=False)
    effective_to = fields.Date(required=False)

    is_active = fields.Boolean(required=False)

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(
            data, FEE_CONFIGURATION_NORMALIZATION_RULES
        )

    @validates_schema
    def validate_period(self, data, **kwargs):
        validate_date_range(data, "effective_from", "effective_to")


class ActiveFeesQuerySchema(Schema):
    at_date = fields.Date(load_default=None)
