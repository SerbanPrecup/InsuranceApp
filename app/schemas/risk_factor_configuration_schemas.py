from marshmallow import Schema, fields, validate, pre_load

RISK_FACTOR_LEVEL = ["country", "county", "city", "building_type"]


class RiskFactorNormalizeMixin:
    @pre_load
    def normalize_fields(self, data, **kwargs):
        if "level" in data and isinstance(data["level"], str):
            data["level"] = data["level"].strip().lower()

        if "reference_id" in data and isinstance(data["reference_id"], str):
            data["reference_id"] = data["reference_id"].strip()

        return data


class PlainRiskFactorConfigurationSchema(Schema):
    id = fields.Int(dump_only=True)

    level = fields.Function(lambda obj: obj.level.value, dump_only=True)

    reference_id = fields.Str(dump_only=True)

    adjustment_percentage = fields.Decimal(
        as_string=True,
        dump_only=True,
    )

    is_active = fields.Bool(dump_only=True)


class RiskFactorConfigurationCreateSchema(RiskFactorNormalizeMixin, Schema):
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


class RiskFactorConfigurationUpdateSchema(RiskFactorNormalizeMixin, Schema):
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
