from marshmallow import Schema, fields, validate

RISK_FACTOR_LEVEL = ["country", "county", "city", "building_type"]


class PlainRiskFactorConfigurationSchema(Schema):
    id = fields.Int(dump_only=True)

    level = fields.Function(lambda obj: obj.level.value)

    reference_id = fields.Str(dump_only=True)

    adjustment_percentage = fields.Decimal(
        as_string=True,
        dump_only=True,
    )

    is_active = fields.Bool(dump_only=True)


class RiskFactorConfigurationCreateSchema(Schema):
    level = fields.Str(
        required=True, validate=validate.OneOf(RISK_FACTOR_LEVEL)
    )

    reference_id = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=100),
    )

    adjustment_percentage = fields.Decimal(
        required=True,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    is_active = fields.Bool(load_default=True)


class RiskFactorConfigurationUpdateSchema(Schema):
    level = fields.Str(
        required=False, validate=validate.OneOf(RISK_FACTOR_LEVEL)
    )

    reference_id = fields.Str(
        required=False,
        validate=validate.Length(min=1, max=100),
    )

    adjustment_percentage = fields.Decimal(
        required=False,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    is_active = fields.Bool(required=False)
