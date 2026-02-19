from marshmallow import Schema, fields, validate, pre_load


CLIENT_TYPE = ["individual", "company"]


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
    def normalize_create(self, data, **kwargs):
        if "client_type" in data and isinstance(data["client_type"], str):
            data["client_type"] = data["client_type"].strip().lower()

        for key in ("name", "identifier"):
            if key in data and isinstance(data[key], str):
                data[key] = data[key].strip()

        for key in ("email", "phone", "address"):
            if key in data and isinstance(data[key], str):
                val = data[key].strip()
                data[key] = val if val else None

        if isinstance(data.get("email"), str):
            data["email"] = data["email"].lower()

        return data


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
    def normalize_update(self, data, **kwargs):
        if "name" in data and isinstance(data["name"], str):
            data["name"] = data["name"].strip()

        for key in ("email", "phone", "address"):
            if key in data and isinstance(data[key], str):
                val = data[key].strip()
                data[key] = val if val else None

        if isinstance(data.get("email"), str):
            data["email"] = data["email"].lower()

        return data
