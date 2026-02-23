from __future__ import annotations

from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    ValidationError,
)


BUILDING_TYPES = ["residential", "office", "industrial"]
STATUS = ["draft", "active", "expired", "cancelled"]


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

    @validates_schema
    def validate_date_range(self, data, **kwargs):
        df = data.get("date_from")
        dt = data.get("date_to")
        if df and dt and df > dt:
            raise ValidationError("from must be <= to")


class ReportRowSchema(Schema):
    group_key = fields.Integer(required=True)
    group_name = fields.String(required=True)
    currency = fields.String(required=True)

    policy_count = fields.Integer(required=True)

    total_final_premium = fields.Decimal(required=True, as_string=True)
    total_final_premium_in_base_currency = fields.Decimal(
        required=True, as_string=True, places=4
    )
