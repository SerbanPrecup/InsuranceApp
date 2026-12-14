from marshmallow import Schema, fields, validate, pre_load
from app.schemas.pagination_schemas import PaginationQuerySchema
from app.schemas.normalizers import (
    apply_normalization_rules,
    normalize_nullable_str_field,
    normalize_str_field,
)
from app.models import ClientType
from app.schemas.validators import enum_values


CLIENT_TYPE = enum_values(ClientType)

CLIENT_CREATE_NORMALIZATION_RULES = {
    "client_type": (normalize_str_field, lambda v: v.strip().lower()),
    "name": (normalize_str_field, lambda v: v.strip()),
    "identifier": (normalize_str_field, lambda v: v.strip()),
    "email": (normalize_nullable_str_field, lambda v: v.strip().lower()),
    "phone": (normalize_nullable_str_field, lambda v: v.strip()),
    "address": (normalize_nullable_str_field, lambda v: v.strip()),
}

CLIENT_UPDATE_NORMALIZATION_RULES = {
    "name": (normalize_str_field, lambda v: v.strip()),
    "email": (normalize_nullable_str_field, lambda v: v.strip().lower()),
    "phone": (normalize_nullable_str_field, lambda v: v.strip()),
    "address": (normalize_nullable_str_field, lambda v: v.strip()),
}


class PlainClientSchema(Schema):
    id = fields.Int(dump_only=True)
    client_type = fields.Function(
        lambda obj: obj.client_type.value, dump_only=True
    )
    name = fields.Str(dump_only=True)
    identifier = fields.Str(dump_only=True)
    email = fields.Email(dump_only=True)
    phone = fields.Str(dump_only=True)
    address = fields.Str(dump_only=True)


class ClientSchema(PlainClientSchema):
    buildings = fields.List(
        fields.Nested("PlainBuildingSchema"), dump_only=True
    )
    policies = fields.List(fields.Nested("PlainPolicySchema"), dump_only=True)


class ClientCreateSchema(Schema):
    client_type = fields.Str(
        required=True, validate=validate.OneOf(CLIENT_TYPE)
    )
    name = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    identifier = fields.Str(
        required=True, validate=validate.Length(min=1, max=30)
    )
    email = fields.Email(
        required=False, allow_none=True, validate=validate.Length(max=100)
    )
    phone = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=1, max=50),
    )
    address = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=1, max=200),
    )

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(
            data, CLIENT_CREATE_NORMALIZATION_RULES
        )


class ClientUpdateSchema(Schema):
    name = fields.Str(required=False, validate=validate.Length(min=1, max=200))
    email = fields.Email(
        required=False, allow_none=True, validate=validate.Length(max=100)
    )
    phone = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=1, max=50),
    )
    address = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.Length(min=1, max=200),
    )

    @pre_load
    def normalize_fields(self, data, **kwargs):
        return apply_normalization_rules(
            data, CLIENT_UPDATE_NORMALIZATION_RULES
        )


class ClientSearchQuerySchema(PaginationQuerySchema):
    name = fields.Str(load_default=None)
    identifier = fields.Str(load_default=None)
