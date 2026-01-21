import pytest

from app.services.client_service import ClientService
from app.services.errors import ConflictError, NotFoundError, ValidationError


def test_create_client_success(db_session):
    svc = ClientService(db_session)
    payload = {
        "client_type": "individual",
        "name": "Ion Popescu",
        "identifier": "ID12345",
        "email": "ion@example.test",
    }

    client = svc.create_client(payload)
    assert client.id is not None
    assert client.name == "Ion Popescu"
    assert client.identifier == "ID12345"


def test_create_client_duplicate_identifier_raises_conflict(db_session):
    svc = ClientService(db_session)
    payload = {"client_type": "individual", "name": "A", "identifier": "DUP"}

    c1 = svc.create_client(payload)
    assert c1.id

    with pytest.raises(ConflictError):
        svc.create_client(
            {"client_type": "individual", "name": "B", "identifier": "DUP"}
        )


def test_create_client_missing_fields(db_session):
    svc = ClientService(db_session)
    with pytest.raises(ValidationError) as exc:
        svc.create_client({})
    for field in ("client_type", "name", "identifier"):
        assert field in exc.value.errors


def test_create_client_duplicate_email(db_session):
    svc = ClientService(db_session)
    payload1 = {
        "client_type": "individual",
        "name": "A",
        "identifier": "ID2",
        "email": "a@b.com",
    }
    payload2 = {
        "client_type": "individual",
        "name": "B",
        "identifier": "ID3",
        "email": "a@b.com",
    }
    svc.create_client(payload1)
    with pytest.raises(ConflictError):
        svc.create_client(payload2)


def test_update_client_duplicate_email(db_session):
    svc = ClientService(db_session)
    payload1 = {
        "client_type": "individual",
        "name": "A",
        "identifier": "ID4",
        "email": "x@y.com",
    }
    payload2 = {
        "client_type": "individual",
        "name": "B",
        "identifier": "ID5",
        "email": "z@w.com",
    }
    c1 = svc.create_client(payload1)
    c2 = svc.create_client(payload2)
    with pytest.raises(Exception):
        svc.update_client(c2.id, {"email": "x@y.com"})


def test_update_client_not_found(db_session):
    svc = ClientService(db_session)
    with pytest.raises(NotFoundError):
        svc.update_client(99999, {"name": "nou"})
