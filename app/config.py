import os

class Config:
    SQLALCHEMY_DATABASE_URI = os.getenv(
        "DATABASE_URL",
        "sqlite:///instance/dev.db"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    API_TITLE = "Insurance API"
    API_VERSION = "v1"
    OPENAPI_VERSION = "3.0.3"
