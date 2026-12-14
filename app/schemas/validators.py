from datetime import date
from enum import Enum

from marshmallow import ValidationError


def validate_date_range(data, start_field, end_field, allow_equal=True):
    start = data.get(start_field)
    end = data.get(end_field)

    if start and end:
        invalid = end < start if allow_equal else end <= start
        if invalid:
            msg = (
                f"{end_field} must be after {start_field}"
                if not allow_equal
                else f"{end_field} must be on or after {start_field}"
            )
            raise ValidationError({end_field: [msg]})


def validate_not_in_past(data, field_name):
    value = data.get(field_name)
    if value and value < date.today():
        raise ValidationError({field_name: ["cannot be in the past"]})


def enum_values(enum: type[Enum]) -> list[str]:
    """Allowed values of a model enum, for validate.OneOf."""
    return [member.value for member in enum]
