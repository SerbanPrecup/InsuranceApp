from marshmallow import Schema, fields, validate, pre_load
from app.schemas.normalizers import (
    apply_normalization_rules,
    normalize_nullable_str_field,
    normalize_str_field,
)
from app.models import BrokerStatus
from app.schemas.validators import enum_values

BROKER_STATUS = enum_values(BrokerStatus)

BROKER_CREATE_NORMALIZATION_RULES = {
    "broker_code": (normalize_str_field, lambda v: v.strip().upper()),
    "name": (
        normalize_str_field,
        lambda v: " ".join(v.strip().split()),
    ),
    "email": (
        normalize_nullable_str_field,
        lambda v: v.strip().lower(),
    ),
    "phone": (normalize_nullable_str_field, lambda v: v.strip()),
    "status": (
        normalize_nullable_str_field,
        lambda v: v.strip().lower(),
    ),
}


BROKER_UPDATE_NORMALIZATION_RULES = {
    "name": (
        normalize_str_field,
        lambda v: " ".join(v.strip().split()),
    ),
    "email": (
        normalize_nullable_str_field,
        lambda v: v.strip().lower(),
    ),
    "phone": (normalize_nullable_str_field, lambda v: v.strip()),
    "status": (
        normalize_nullable_str_field,
        lambda v: v.strip().lower(),
    ),
}


class PlainBrokerSchema(Schema):
    id = fields.Int(dump_only=True)
    broker_code = fields.Str(dump_only=True)
    name = fields.Str(dump_only=True)
    email = fields.Email(dump_only=True)
    phone = fields.Str(dump_only=True)
    status = fields.Function(lambda obj: obj.status.value, dump_only=True)
    commission_percentage = fields.Decimal(dump_only=True, as_string=True)


class BrokerSchema(PlainBrokerSchema):
    policies = fields.List(fields.Nested("PlainPolicySchema", dump_only=True))


class BrokerCreateSchema(Schema):
    broker_code = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=50),
    )
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=200),
    )
    email = fields.Email(
        required=False,
        allow_none=True,
        validate=validate.Length(max=100),
    )
    phone = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=3, max=50),
    )
    commission_percentage = fields.Decimal(
        required=True,
        as_string=True,
        validate=validate.Range(min=0, max=1),
    )
    status = fields.Str(
        required=False,
        validate=validate.OneOf(BROKER_STATUS),
        load_default="active",
    )

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(
            data, BROKER_CREATE_NORMALIZATION_RULES
        )


class BrokerUpdateSchema(Schema):
    name = fields.Str(required=False, validate=validate.Length(min=1, max=200))
    email = fields.Email(
        required=False,
        allow_none=True,
        validate=validate.Length(max=100),
    )
    phone = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=3, max=50),
    )
    commission_percentage = fields.Decimal(
        required=False,
        as_string=True,
        validate=validate.Range(min=0, max=1),
    )
    status = fields.Str(
        required=False,
        validate=validate.OneOf(BROKER_STATUS),
    )

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(
            data, BROKER_UPDATE_NORMALIZATION_RULES
        )
