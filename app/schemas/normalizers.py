def normalize_str_field(data, field_name, transform):
    value = data.get(field_name)
    if not isinstance(value, str):
        return
    data[field_name] = transform(value)


def normalize_nullable_str_field(data, field_name, transform):
    value = data.get(field_name)
    if not isinstance(value, str):
        return

    normalized = transform(value)
    data[field_name] = normalized if normalized else None


def apply_normalization_rules(data, rules):
    for field, (normalizer, transform) in rules.items():
        normalizer(data, field, transform)

    return data
