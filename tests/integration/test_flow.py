from tests.helpers import seed_minimal_geo, client_payload, building_payload


def test_create_client_and_building_flow(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv = client.post("/api/brokers/clients", json=client_payload(identifier="INT-42"))
    assert rv.status_code == 201
    created = rv.get_json()
    client_id = created["id"]

    rv2 = client.post(
        f"/api/brokers/clients/{client_id}/buildings", json=building_payload(city.id)
    )
    assert rv2.status_code == 201
    b = rv2.get_json()
    assert b["owner_id"] == client_id
    building_id = b["id"]

    rv3 = client.get(f"/api/brokers/clients/{client_id}")
    assert rv3.status_code == 200
    data = rv3.get_json()
    assert "buildings" in data
    assert any(bb["id"] == building_id for bb in data["buildings"])
