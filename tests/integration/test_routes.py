import uuid

from tests.helpers import building_payload, client_payload, seed_minimal_geo


def _uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def test_geography_routes_list(client, db_session):
    country, county, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv = client.get("/api/brokers/countries?page=1&page_size=10")
    assert rv.status_code == 200
    data = rv.get_json()
    assert any(c["id"] == country.id for c in data)
    assert rv.headers.get("X-Total-Count") is not None
    assert rv.headers.get("X-Page") == "1"
    assert rv.headers.get("X-Page-Size") == "10"

    rv2 = client.get(
        f"/api/brokers/countries/{country.id}/counties?page=1&page_size=10"
    )
    assert rv2.status_code == 200
    data2 = rv2.get_json()
    assert any(cn["id"] == county.id for cn in data2)

    rv3 = client.get(f"/api/brokers/counties/{county.id}/cities?page=1&page_size=10")
    assert rv3.status_code == 200
    data3 = rv3.get_json()
    assert any(ct["id"] == city.id for ct in data3)


def test_clients_routes_list_and_get(client, db_session):
    rv1 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=_uid("ROUTE"),
            name="Alpha",
            email=f"alpha-{_uid('mail')}@example.test",
        ),
    )
    rv2 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=_uid("ROUTE"),
            name="Beta",
            email=f"beta-{_uid('mail')}@example.test",
        ),
    )
    assert rv1.status_code == 201
    assert rv2.status_code == 201

    client_id = rv1.get_json()["id"]

    rv = client.get("/api/brokers/clients?name=Alpha&page=1&page_size=10")
    assert rv.status_code == 200
    data = rv.get_json()
    assert any(c["id"] == client_id for c in data)
    assert rv.headers.get("X-Total-Count") is not None
    assert rv.headers.get("X-Page") == "1"
    assert rv.headers.get("X-Page-Size") == "10"

    rv_get = client.get(f"/api/brokers/clients/{client_id}")
    assert rv_get.status_code == 200
    assert rv_get.get_json()["id"] == client_id


def test_buildings_routes_list_and_get(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_client = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=_uid("ROUTE-BLD"),
            name="Builder",
            email=f"builder-{_uid('mail')}@example.test",
        ),
    )
    assert rv_client.status_code == 201
    client_id = rv_client.get_json()["id"]

    rv_build = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value="150000"),
    )
    assert rv_build.status_code == 201
    building_id = rv_build.get_json()["id"]

    rv_list = client.get(
        f"/api/brokers/clients/{client_id}/buildings?page=1&page_size=10"
    )
    assert rv_list.status_code == 200
    data = rv_list.get_json()
    assert any(b["id"] == building_id for b in data)
    assert rv_list.headers.get("X-Total-Count") is not None
    assert rv_list.headers.get("X-Page") == "1"
    assert rv_list.headers.get("X-Page-Size") == "10"

    rv_get = client.get(f"/api/brokers/buildings/{building_id}")
    assert rv_get.status_code == 200
    assert rv_get.get_json()["id"] == building_id


def test_clients_routes_invalid_email_validation(client, db_session):
    rv = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=_uid("EMAIL"),
            name="Invalid Email",
            email="not-an-email",
        ),
    )
    assert rv.status_code == 422


def test_buildings_routes_negative_insured_value_validation(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_client = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=_uid("NEG-VAL"),
            name="Negative Value Owner",
            email=f"neg-{_uid('mail')}@example.test",
        ),
    )
    assert rv_client.status_code == 201
    client_id = rv_client.get_json()["id"]

    rv_build = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value=-1),
    )
    assert rv_build.status_code == 422


def test_routes_error_handlers(client, db_session):
    rv = client.get("/api/brokers/clients?page=0")
    assert rv.status_code == 400

    dup_identifier = _uid("DUP")
    rv1 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=dup_identifier,
            name="Dup One",
            email=f"dup-{_uid('mail')}@example.test",
        ),
    )
    assert rv1.status_code == 201
    rv2 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=dup_identifier,
            name="Dup Two",
            email=f"dup2-{_uid('mail')}@example.test",
        ),
    )
    assert rv2.status_code == 409

    rv3 = client.get("/api/brokers/countries/9999/counties")
    assert rv3.status_code == 404
