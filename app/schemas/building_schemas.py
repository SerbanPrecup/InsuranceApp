from marshmallow import Schema, fields, validate, pre_load

BUILDING_TYPES = ["residential", "office", "industrial"]
RISK_INDICATORS = ["flood_zone", "earthquake"]


class PlainBuildingSchema(Schema):
    id = fields.Int(dump_only=True)

    owner_id = fields.Int(dump_only=True)
    city_id = fields.Int(dump_only=True)

    street = fields.Str(dump_only=True)
    number = fields.Str(dump_only=True)

    construction_year = fields.Int(dump_only=True)
    building_type = fields.Function(
        lambda obj: obj.building_type.value, dump_only=True
    )

    floors = fields.Int(dump_only=True)

    surface_area = fields.Decimal(dump_only=True, as_string=True)
    insured_value = fields.Decimal(dump_only=True)
    risk_indicator = fields.Function(
        lambda obj: obj.risk_indicator.value if obj.risk_indicator else None,
        dump_only=True,
    )


class BuildingSchema(PlainBuildingSchema):
    owner = fields.Nested("PlainClientSchema", dump_only=True)
    city = fields.Nested("PlainCitySchema", dump_only=True)
    policies = fields.List(fields.Nested("PlainPolicySchema"), dump_only=True)


class BuildingCreateSchema(Schema):
    city_id = fields.Int(required=True, validate=validate.Range(min=1))
    street = fields.Str(
        required=True, validate=validate.Length(min=1, max=100)
    )
    number = fields.Str(required=True, validate=validate.Length(min=1, max=10))
    construction_year = fields.Int(
        allow_none=True, validate=validate.Range(min=1800, max=2026)
    )
    building_type = fields.Str(
        required=True, validate=validate.OneOf(BUILDING_TYPES)
    )
    floors = fields.Int(allow_none=True, validate=validate.Range(min=0))
    surface_area = fields.Decimal(
        allow_none=True, as_string=True, validate=validate.Range(min=0)
    )
    insured_value = fields.Decimal(
        required=True, as_string=True, validate=validate.Range(min=0.01)
    )
    risk_indicator = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.OneOf(RISK_INDICATORS),
    )

    @pre_load
    def normalize_strings(self, data, **kwargs):
        for key in ("building_type", "risk_indicator"):
            if key in data and isinstance(data[key], str):
                val = data[key].strip().lower()
                data[key] = val if val else None

        for key in ("street", "number"):
            if key in data and isinstance(data[key], str):
                data[key] = data[key].strip()

        return data


class BuildingUpdateSchema(Schema):
    street = fields.Str(
        required=False, validate=validate.Length(min=1, max=100)
    )
    number = fields.Str(
        required=False, validate=validate.Length(min=1, max=10)
    )
    construction_year = fields.Int(
        required=False,
        allow_none=True,
        validate=validate.Range(min=1800, max=2026),
    )
    building_type = fields.Str(
        required=False, validate=validate.OneOf(BUILDING_TYPES)
    )
    floors = fields.Int(
        required=False, allow_none=True, validate=validate.Range(min=0)
    )
    surface_area = fields.Decimal(
        required=False,
        allow_none=True,
        as_string=True,
        validate=validate.Range(min=0),
    )
    insured_value = fields.Decimal(
        required=False,
        allow_none=True,
        as_string=True,
        validate=validate.Range(min=0.01),
    )
    risk_indicator = fields.Str(
        required=False,
        allow_none=True,
        validate=validate.OneOf(RISK_INDICATORS),
    )

    @pre_load
    def normalize_fields(self, data, **kwargs):
        for key in ("building_type", "risk_indicator"):
            if key in data and isinstance(data[key], str):
                val = data[key].strip().lower()
                data[key] = val if val else None

        for key in ("street", "number"):
            if key in data and isinstance(data[key], str):
                data[key] = data[key].strip()

        return data
