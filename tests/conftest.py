import os
import sys
import pytest
from sqlalchemy.pool import StaticPool

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from app import create_app  # noqa: E402
from app.extensions import db as _db  # noqa: E402
from app.utils.expiration_sync import LAST_SYNC_DAY  # noqa: E402


@pytest.fixture(scope="session")
def app():
    test_config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite+pysqlite:///:memory:",
        "SQLALCHEMY_ENGINE_OPTIONS": {
            "connect_args": {"check_same_thread": False},
            "poolclass": StaticPool,
        },
    }

    app = create_app(test_config=test_config)
    return app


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


@pytest.fixture(autouse=True)
def reset_expiration_sync_cache(app):
    """Each test starts as if no request had run today in this worker."""
    app.extensions.pop(LAST_SYNC_DAY, None)
