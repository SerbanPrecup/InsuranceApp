from marshmallow import (
    Schema,
    fields,
    validate,
    validates_schema,
    ValidationError,
    pre_load,
)

FEE_TYPES = ["broker_commission", "risk_adjustment", "admin_fee"]


class PlainFeeConfigurationSchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)

    fee_type = fields.Function(lambda obj: obj.fee_type.value, dump_only=True)

    percentage = fields.Decimal(
        as_string=True,
        dump_only=True,
    )

    effective_from = fields.Date(dump_only=True)
    effective_to = fields.Date(dump_only=True)

    is_active = fields.Boolean(dump_only=True)


class FeeConfigurationCreateSchema(Schema):
    name = fields.Str(
        required=True,
        validate=validate.Length(min=1, max=200),
    )

    fee_type = fields.Str(required=True, validate=validate.OneOf(FEE_TYPES))

    percentage = fields.Decimal(
        required=True,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    effective_from = fields.Date(required=False)
    effective_to = fields.Date(required=False)

    is_active = fields.Boolean(load_default=True)

    @pre_load
    def normalize_fields(self, data, **kwargs):
        if "name" in data and isinstance(data["name"], str):
            data["name"] = " ".join(data["name"].strip().split())

        if "fee_type" in data and isinstance(data["fee_type"], str):
            data["fee_type"] = data["fee_type"].strip().lower()

        return data

    @validates_schema
    def validate_period(self, data, **kwargs):
        start = data.get("effective_from")
        end = data.get("effective_to")

        if start and end and start > end:
            raise ValidationError(
                "effective_from must be before or equal to effective_to",
                field_name="effective_from",
            )


class FeeConfigurationUpdateSchema(Schema):
    name = fields.Str(
        required=False,
        validate=validate.Length(min=1, max=200),
    )

    fee_type = fields.Str(required=False, validate=validate.OneOf(FEE_TYPES))

    percentage = fields.Decimal(
        required=False,
        as_string=True,
        validate=validate.Range(min=-1, max=1),
    )

    effective_from = fields.Date(required=False)
    effective_to = fields.Date(required=False)

    is_active = fields.Boolean(required=False)

    @pre_load
    def normalize_fields(self, data, **kwargs):
        if "name" in data and isinstance(data["name"], str):
            data["name"] = " ".join(data["name"].strip().split())

        if "fee_type" in data and isinstance(data["fee_type"], str):
            data["fee_type"] = data["fee_type"].strip().lower()

        return data

    @validates_schema
    def validate_period(self, data, **kwargs):
        start = data.get("effective_from")
        end = data.get("effective_to")

        if start and end and start > end:
            raise ValidationError(
                "effective_from must be before or equal to effective_to",
                field_name="effective_from",
            )
