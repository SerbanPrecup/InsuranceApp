import pytest
from unittest.mock import Mock
from sqlalchemy.exc import IntegrityError

from app.services.client_service import ClientService
from app.services.errors import ValidationError, NotFoundError, ConflictError
from app.models.client import ClientModel, ClientType
from app.repositories.client_repository import ClientRepository


def make_client_model(
    identifier="ID1", client_type=ClientType.individual, name="Name"
):
    return ClientModel(
        client_type=client_type, name=name, identifier=identifier
    )


def test_create_client_success_commits_and_returns_model():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    repo.get_by_identifier.return_value = None
    repo.get_by_email.return_value = None
    repo.get_by_phone.return_value = None
    repo.add.side_effect = lambda c: c

    svc = ClientService(session, repo=repo)

    payload = {
        "client_type": "individual",
        "name": "Ion Popescu",
        "identifier": "ID-123",
        "email": "ion@example.test",
    }

    created = svc.create_client(payload)

    assert isinstance(created, ClientModel)
    assert created.identifier == "ID-123"
    assert created.name == "Ion Popescu"
    assert created.client_type == ClientType.individual

    repo.get_by_identifier.assert_called_once_with("ID-123")
    repo.add.assert_called_once()
    session.commit.assert_called_once()
    session.rollback.assert_not_called()


def test_create_client_duplicate_identifier_raises_conflict():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    repo.get_by_identifier.return_value = make_client_model(identifier="DUP")

    svc = ClientService(session, repo=repo)

    with pytest.raises(ConflictError):
        svc.create_client(
            {"client_type": "individual", "name": "A", "identifier": "DUP"}
        )

    session.commit.assert_not_called()
    session.rollback.assert_not_called()


def test_create_client_integrity_error_rollbacks_and_raises_validation():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    repo.get_by_identifier.return_value = None
    repo.add.side_effect = lambda c: c
    session.commit.side_effect = IntegrityError(
        "stmt", "params", Exception("db")
    )

    svc = ClientService(session, repo=repo)

    with pytest.raises(ValidationError):
        svc.create_client(
            {"client_type": "individual", "name": "A", "identifier": "IDX"}
        )

    session.rollback.assert_called_once()


def test_update_client_not_found_raises_not_found():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    repo.get_by_id.return_value = None

    svc = ClientService(session, repo=repo)

    with pytest.raises(NotFoundError):
        svc.update_client(999, {"name": "X"})


def test_update_client_identifier_change_forbidden():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    existing = make_client_model(identifier="ID1")
    repo.get_by_id.return_value = existing

    svc = ClientService(session, repo=repo)

    with pytest.raises(ValidationError):
        svc.update_client(existing.id, {"identifier": "NEW"})


def test_update_client_uses_raw_string_fields_and_commit():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    existing = make_client_model(identifier="ID2", name="Old Name")
    repo.get_by_email.return_value = None
    repo.get_by_phone.return_value = None
    repo.get_by_id.return_value = existing

    svc = ClientService(session, repo=repo)

    payload = {
        "name": "  New Name  ",
        "email": "  e@x.t  ",
        "phone": "  +400  ",
    }
    updated = svc.update_client(existing.id, payload)

    assert updated.name == "  New Name  "
    assert updated.email == "  e@x.t  "
    assert updated.phone == "  +400  "
    session.commit.assert_called_once()


def test_update_client_integrity_error_rollbacks_and_raises():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    existing = make_client_model(identifier="ID3", name="Old")
    repo.get_by_id.return_value = existing
    session.commit.side_effect = IntegrityError(
        "stmt", "params", Exception("db")
    )

    svc = ClientService(session, repo=repo)

    with pytest.raises(ValidationError):
        svc.update_client(existing.id, {"name": "X"})

    session.rollback.assert_called_once()


def test_get_client_by_id_not_found_raises():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    repo.get_by_id.return_value = None

    svc = ClientService(session, repo=repo)

    with pytest.raises(NotFoundError):
        svc.get_client_by_id(1234)


def test_get_client_by_id_returns_model():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    client = make_client_model(identifier="IDX", name="Some")
    repo.get_by_id.return_value = client

    svc = ClientService(session, repo=repo)

    res = svc.get_client_by_id(1)
    assert res is client


def test_search_clients_by_identifier_returns_single():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    client = make_client_model(identifier="SINGLE")
    repo.get_by_identifier.return_value = client

    svc = ClientService(session, repo=repo)

    items, total = svc.search_clients(
        name=None, identifier="SINGLE", page=1, page_size=10
    )
    assert items == [client]
    assert total == 1
    repo.get_by_identifier.assert_called_once_with("SINGLE")


def test_search_clients_by_name_delegates_to_repo():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    expected_list = [
        make_client_model(identifier="A1"),
        make_client_model(identifier="A2"),
    ]
    repo.search_by_name_paginated.return_value = (expected_list, 2)

    svc = ClientService(session, repo=repo)

    items, total = svc.search_clients(
        name="pop", identifier=None, page=2, page_size=5
    )
    repo.search_by_name_paginated.assert_called_once_with(
        name="pop", limit=5, offset=5
    )
    assert items == expected_list
    assert total == 2


def test_search_clients_list_paginated_default():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    repo.list_paginated.return_value = ([make_client_model("X")], 1)

    svc = ClientService(session, repo=repo)

    items, total = svc.search_clients(
        name=None, identifier=None, page=1, page_size=20
    )
    repo.list_paginated.assert_called_once_with(limit=20, offset=0)
    assert total == 1
    assert items


def test_search_clients_invalid_page_raises_validation():
    session = Mock()
    repo = Mock(spec=ClientRepository)

    svc = ClientService(session, repo=repo)

    with pytest.raises(ValidationError):
        svc.search_clients(name=None, identifier=None, page=0, page_size=10)

    with pytest.raises(ValidationError):
        svc.search_clients(name=None, identifier=None, page=1, page_size=0)


def test_delete_client_refused_when_it_has_policies():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    repo.get_by_id.return_value = make_client_model()
    repo.has_policies.return_value = True

    with pytest.raises(ConflictError):
        ClientService(session, repo=repo).delete_client(1)
    repo.delete.assert_not_called()
    session.commit.assert_not_called()


def test_delete_client_without_policies():
    session = Mock()
    repo = Mock(spec=ClientRepository)
    client = make_client_model()
    repo.get_by_id.return_value = client
    repo.has_policies.return_value = False

    ClientService(session, repo=repo).delete_client(1)

    repo.delete.assert_called_once_with(client)
    session.commit.assert_called_once()


def test_delete_client_not_found():
    repo = Mock(spec=ClientRepository)
    repo.get_by_id.return_value = None

    with pytest.raises(NotFoundError):
        ClientService(Mock(), repo=repo).delete_client(404)
