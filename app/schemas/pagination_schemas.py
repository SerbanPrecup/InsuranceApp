from marshmallow import Schema, fields

# Query string schemas: they parse types and defaults; page / page_size
# limits are checked by the services.


class PaginationQuerySchema(Schema):
    page = fields.Int(load_default=1)
    page_size = fields.Int(load_default=20)


class GeographyPaginationQuerySchema(PaginationQuerySchema):
    page_size = fields.Int(load_default=100)
