import os


class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://insurance_user:insurance_pass@localhost:5432/insurance",
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    API_TITLE = "Insurance API"
    API_VERSION = "v1"
    OPENAPI_VERSION = "3.0.3"
