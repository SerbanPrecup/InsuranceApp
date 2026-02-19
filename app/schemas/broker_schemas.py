from marshmallow import Schema, fields, validate, pre_load

BROKER_STATUS = ["active", "inactive"]


def _normalize_str_field(data, field_name, transform):
    value = data.get(field_name)
    if not isinstance(value, str):
        return
    data[field_name] = transform(value)


def _normalize_nullable_str_field(data, field_name, transform):
    value = data.get(field_name)
    if not isinstance(value, str):
        return

    normalized = transform(value)
    data[field_name] = normalized if normalized else None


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
        _normalize_str_field(
            data,
            "broker_code",
            lambda value: value.strip().upper(),
        )
        _normalize_str_field(
            data,
            "name",
            lambda value: " ".join(value.strip().split()),
        )
        _normalize_nullable_str_field(
            data,
            "email",
            lambda value: value.strip().lower(),
        )
        _normalize_nullable_str_field(
            data,
            "phone",
            lambda value: value.strip(),
        )
        _normalize_nullable_str_field(
            data,
            "status",
            lambda value: value.strip().lower(),
        )

        return data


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
        _normalize_str_field(
            data,
            "name",
            lambda value: " ".join(value.strip().split()),
        )
        _normalize_nullable_str_field(
            data,
            "email",
            lambda value: value.strip().lower(),
        )
        _normalize_nullable_str_field(
            data,
            "phone",
            lambda value: value.strip(),
        )
        _normalize_nullable_str_field(
            data,
            "status",
            lambda value: value.strip().lower(),
        )

        return data
