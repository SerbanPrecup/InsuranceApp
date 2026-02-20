from datetime import date
from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    ValidationError,
    pre_load,
)

STATUS = ["draft", "active", "expired", "cancelled"]


class PlainPolicySchema(Schema):
    id = fields.Int(dump_only=True)
    policy_number = fields.Str(dump_only=True)
    status = fields.Function(lambda obj: obj.status.value, dump_only=True)
    start_date = fields.Date(dump_only=True)
    end_date = fields.Date(dump_only=True)
    base_premium = fields.Decimal(as_string=True, dump_only=True)
    final_premium = fields.Decimal(as_string=True, dump_only=True)
    activated_at = fields.DateTime(allow_none=True, dump_only=True)
    cancelled_at = fields.DateTime(allow_none=True, dump_only=True)
    cancellation_reason = fields.Str(allow_none=True, dump_only=True)
    created_at = fields.DateTime(dump_only=True)
    updated_at = fields.DateTime(dump_only=True)


class PolicySchema(PlainPolicySchema):
    client = fields.Nested("PlainClientSchema", dump_only=True)
    building = fields.Nested("PlainBuildingSchema", dump_only=True)
    broker = fields.Nested("PlainBrokerSchema", dump_only=True)
    currency = fields.Nested("PlainCurrencySchema", dump_only=True)


class PolicyCreateSchema(Schema):
    client_id = fields.Int(required=True, validate=validate.Range(min=1))
    building_id = fields.Int(required=True, validate=validate.Range(min=1))
    broker_id = fields.Int(required=True, validate=validate.Range(min=1))
    currency_id = fields.Int(required=True, validate=validate.Range(min=1))
    base_premium = fields.Decimal(
        required=True,
        as_string=True,
        validate=validate.Range(min=0, min_inclusive=False),
    )
    start_date = fields.Date(required=True)
    end_date = fields.Date(required=True)

    @validates_schema
    def validate_dates(self, data, **kwargs):
        start = data.get("start_date")
        end = data.get("end_date")

        if start and end and end <= start:
            raise ValidationError({"end_date": ["must be after start_date"]})

        if start and start < date.today():
            raise ValidationError({"start_date": ["cannot be in the past"]})


class PolicyCancelSchema(Schema):
    reason = fields.Str(
        required=True, validate=validate.Length(min=1, max=500)
    )

    @pre_load
    def normalize_reason(self, data, **kwargs):
        if "reason" in data and isinstance(data["reason"], str):
            data["reason"] = " ".join(data["reason"].strip().split())
        return data
