from datetime import date, timedelta
from uuid import uuid4
from tests.helpers import (
    broker_payload,
    building_payload,
    client_payload,
    currency_payload,
    fee_payload,
    risk_factor_payload,
    seed_minimal_geo,
)


def test_full_flow_client_building_policy(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="BRK-INT-01",
            name="Integration Broker",
            email="broker@test.com",
            phone="+40700000003",
            commission_percentage=0.01,
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    broker_id = rv.get_json()["id"]

    rv = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code="EUX",
            name="Euro",
            exchange_rate_to_base="4.95",
            is_active=True,
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    currency_id = rv.get_json()["id"]

    rv = client.post(
        "/api/admin/fees",
        json=fee_payload(
            name="Admin Fee INT",
            fee_type="broker_commission",
            percentage="0.10",
            effective_from=date.today() - timedelta(days=1),
            effective_to=date.today() + timedelta(days=365),
            is_active=True,
        ),
    )
    assert rv.status_code == 201, rv.get_json()

    rv = client.post(
        "/api/admin/risk-factors",
        json=risk_factor_payload(
            level="building_type",
            reference_id="residential",
            adjustment_percentage="0.10",
            is_active=True,
        ),
    )
    assert rv.status_code == 201, rv.get_json()

    rv = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier="INT-43",
            email=f"int-{uuid4().hex[:8]}@example.test",
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    created_client = rv.get_json()
    client_id = created_client["id"]

    rv2 = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id),
    )
    assert rv2.status_code == 201, rv2.get_json()
    created_building = rv2.get_json()
    assert created_building["owner_id"] == client_id
    building_id = created_building["id"]

    rv3 = client.get(f"/api/brokers/clients/{client_id}")
    assert rv3.status_code == 200, rv3.get_json()
    data = rv3.get_json()
    assert "buildings" in data
    assert any(bb["id"] == building_id for bb in data["buildings"])

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv4 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client_id,
            "building_id": building_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "100.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv4.status_code == 201, rv4.get_json()
    created_policy = rv4.get_json()
    policy_id = created_policy["id"]
    assert created_policy["status"] == "draft"
    assert created_policy["final_premium"] is not None

    rv5 = client.post(f"/api/brokers/policies/{policy_id}/activate")
    assert rv5.status_code == 200, rv5.get_json()
    activated_policy = rv5.get_json()
    assert activated_policy["status"] == "active"
    assert activated_policy["activated_at"] is not None

    rv6 = client.get(f"/api/brokers/clients/{client_id}")
    assert rv6.status_code == 200, rv6.get_json()
    data2 = rv6.get_json()
    assert "policies" in data2
    assert any(pp["id"] == policy_id for pp in data2["policies"])
    assert data2["policies"][0]["building_id"] == building_id

    # Once a policy exists, neither the building nor the client can be deleted.
    rv7 = client.delete(f"/api/brokers/buildings/{building_id}")
    assert rv7.status_code == 409, rv7.get_json()
    assert rv7.get_json()["field"] == "policies"

    rv8 = client.delete(f"/api/brokers/clients/{client_id}")
    assert rv8.status_code == 409, rv8.get_json()
    assert client.get(f"/api/brokers/clients/{client_id}").status_code == 200


def test_delete_building_and_client_without_policies(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=f"DEL-{uuid4().hex[:8]}",
            email=f"del-{uuid4().hex[:8]}@example.test",
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    client_id = rv.get_json()["id"]

    building_ids = []
    for number in ("1", "2"):
        rv = client.post(
            f"/api/brokers/clients/{client_id}/buildings",
            json=building_payload(city.id, number=number),
        )
        assert rv.status_code == 201, rv.get_json()
        building_ids.append(rv.get_json()["id"])

    # A single building goes on its own.
    rv = client.delete(f"/api/brokers/buildings/{building_ids[0]}")
    assert rv.status_code == 204
    assert client.get(f"/api/brokers/buildings/{building_ids[0]}").status_code == 404

    # Deleting the client also deletes its remaining buildings.
    rv = client.delete(f"/api/brokers/clients/{client_id}")
    assert rv.status_code == 204
    assert client.get(f"/api/brokers/clients/{client_id}").status_code == 404
    assert client.get(f"/api/brokers/buildings/{building_ids[1]}").status_code == 404

    assert client.delete(f"/api/brokers/clients/{client_id}").status_code == 404
