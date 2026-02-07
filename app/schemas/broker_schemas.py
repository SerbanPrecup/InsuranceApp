from marshmallow import Schema, fields, validate

BROKER_STATUS = ["active", "inactive"]


class PlainBrokerSchema(Schema):
    id = fields.Int(dump_only=True)
    broker_code = fields.Str(dump_only=True, validate=validate.Length(min=1, max=50))
    name = fields.Str(required=True, validate=validate.Length(min=1, max=200))
    email = fields.Email(
        required=False, allow_none=True, validate=validate.Length(max=100)
    )
    phone = fields.Str(
        required=False, allow_none=True, validate=validate.Length(min=3, max=50)
    )
    status = fields.Function(lambda obj: obj.status.value)
    commission_percentage = fields.Decimal(
        required=False,
        allow_none=True,
        as_string=True,
        validate=validate.Range(min=0, max=100),
    )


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
        allow_none=True,
        validate=validate.Range(min=0, max=100),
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
        allow_none=True,
        as_string=True,
        validate=validate.Range(min=0, max=100),
    )
