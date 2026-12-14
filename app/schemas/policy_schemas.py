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
from app.schemas.validators import validate_date_range, validate_not_in_past

STATUS = ["draft", "active", "expired", "cancelled"]

POLICY_CANCEL_NORMALIZATION_RULES = {
    "reason": (normalize_str_field, lambda v: " ".join(v.strip().split())),
}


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
        validate_date_range(data, "start_date", "end_date", allow_equal=False)
        validate_not_in_past(data, "start_date")


class PolicyPreviewSchema(Schema):
    base_premium = fields.Decimal(as_string=True, dump_only=True)
    fee_percentage = fields.Decimal(as_string=True, dump_only=True)
    risk_percentage = fields.Decimal(as_string=True, dump_only=True)
    broker_percentage = fields.Decimal(as_string=True, dump_only=True)
    total_percentage = fields.Decimal(as_string=True, dump_only=True)
    final_premium = fields.Decimal(as_string=True, dump_only=True)


class PolicyCancelSchema(Schema):
    reason = fields.Str(
        required=True, validate=validate.Length(min=1, max=500)
    )

    @pre_load
    def normalize_reason(self, data, **kwargs):
        return apply_normalization_rules(
            data, POLICY_CANCEL_NORMALIZATION_RULES
        )


class PolicyListQuerySchema(Schema):
    """Query string of the policy list (camelCase, unlike other lists).

    Status and dates stay strings here: PolicyService validates them.
    """

    client_id = fields.Int(data_key="clientId", load_default=None)
    broker_id = fields.Int(data_key="brokerId", load_default=None)
    status = fields.Str(load_default=None)
    start_date = fields.Str(data_key="startDate", load_default=None)
    end_date = fields.Str(data_key="endDate", load_default=None)
    page = fields.Int(load_default=1)
    page_size = fields.Int(data_key="pageSize", load_default=20)
