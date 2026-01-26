import os
import sys
import pytest
from dotenv import load_dotenv
from sqlalchemy.engine.url import make_url
import psycopg2

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app import create_app
from app.extensions import db as _db


@pytest.fixture(scope="session")
def app():
    load_dotenv(".env.test", override=True)
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL must be set to run tests")

    if database_url.endswith("/insurance"):
        raise RuntimeError(
            "Refusing to run tests against DEV database. Use /insurance_test in .env.test"
        )

    _ensure_test_database_exists(database_url)

    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": database_url,
    }

    app = create_app(test_config=test_config)
    return app


def _ensure_test_database_exists(database_url: str) -> None:
    url = make_url(database_url)
    db_name = url.database
    if not db_name:
        raise RuntimeError("DATABASE_URL must include a database name")

    admin_url = url.set(database="postgres")
    conn = psycopg2.connect(
        dbname=admin_url.database,
        user=admin_url.username,
        password=admin_url.password,
        host=admin_url.host,
        port=admin_url.port,
    )
    try:
        conn.autocommit = True
        with conn.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (db_name,))
            exists = cursor.fetchone() is not None
            if not exists:
                cursor.execute(f'CREATE DATABASE "{db_name}"')
    finally:
        conn.close()


@pytest.fixture(scope="session")
def _db_setup(app):
    with app.app_context():
        _db.engine.dispose()
        _db.create_all()
        yield _db
        _db.drop_all()


@pytest.fixture(scope="function")
def db_session(_db_setup, app):
    with app.app_context():
        yield _db.session
        _db.session.rollback()
        _db.session.remove()


@pytest.fixture(scope="function")
def client(app, db_session):
    with app.test_client() as client:
        yield client
