from marshmallow import Schema, fields


class PlainCountrySchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)


class PlainCountySchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)
    country_id = fields.Int(dump_only=True)


class PlainCitySchema(Schema):
    id = fields.Int(dump_only=True)
    name = fields.Str(dump_only=True)
    county_id = fields.Int(dump_only=True)


class CountrySchema(PlainCountrySchema):
    counties = fields.List(fields.Nested("PlainCountySchema"), dump_only=True)


class CountySchema(PlainCountySchema):
    country = fields.Nested("PlainCountrySchema", dump_only=True)
    cities = fields.List(fields.Nested("PlainCitySchema"), dump_only=True)


class CitySchema(PlainCitySchema):
    county = fields.Nested("PlainCountySchema", dump_only=True)
    buildings = fields.List(
        fields.Nested("PlainBuildingSchema"), dump_only=True
    )


class CountyLocationSchema(PlainCountySchema):
    country = fields.Nested(PlainCountrySchema, dump_only=True)


class CityLocationSchema(PlainCitySchema):
    county = fields.Nested(CountyLocationSchema, dump_only=True)
