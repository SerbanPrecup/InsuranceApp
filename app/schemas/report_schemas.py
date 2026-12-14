from __future__ import annotations
from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    pre_load,
)
from app.schemas.normalizers import (
    apply_normalization_rules,
    normalize_nullable_str_field,
)
from app.schemas.validators import validate_date_range, enum_values
from app.models import BuildingType, PolicyStatus


BUILDING_TYPES = enum_values(BuildingType)
STATUS = enum_values(PolicyStatus)

REPORT_QUERY_NORMALIZATION_RULES = {
    "status": (normalize_nullable_str_field, lambda v: v.strip().lower()),
    "buildingType": (
        normalize_nullable_str_field,
        lambda v: v.strip().lower(),
    ),
    "currency": (normalize_nullable_str_field, lambda v: v.strip().upper()),
}


class ReportQuerySchema(Schema):
    date_from = fields.Date(required=True, data_key="from")
    date_to = fields.Date(required=True, data_key="to")

    status = fields.Str(
        required=False,
        validate=validate.OneOf(STATUS),
        data_key="status",
    )
    currency = fields.String(required=False)

    building_type = fields.Str(
        required=False,
        validate=validate.OneOf(BUILDING_TYPES),
        data_key="buildingType",
    )

    @pre_load
    def normalize_string(self, data, **kwargs):
        data = data.copy()
        return apply_normalization_rules(
            data, REPORT_QUERY_NORMALIZATION_RULES
        )

    @validates_schema
    def validate_date_range(self, data, **kwargs):
        validate_date_range(data, "date_from", "date_to")


class ReportRowSchema(Schema):
    group_key = fields.Integer(required=True)
    group_name = fields.String(required=True)
    currency = fields.String(required=True)

    policy_count = fields.Integer(required=True)

    total_final_premium = fields.Decimal(required=True, as_string=True)
    total_final_premium_in_base_currency = fields.Decimal(
        required=True, as_string=True, places=4
    )
