from marshmallow import Schema, fields, validate


CLIENT_TYPE = ["individual", "company"]


class PlainClientSchema(Schema):
    id = fields.Int(dump_only=True)
    client_type = fields.Function(lambda obj: obj.client_type.value)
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
