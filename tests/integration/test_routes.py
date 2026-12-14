from decimal import Decimal
import uuid
from datetime import date, timedelta

from app.models import AppStateModel, PolicyModel, PolicyStatus
from app.utils.expiration_sync import LAST_SYNC_DAY

from tests.helpers import (
    broker_payload,
    building_payload,
    client_payload,
    currency_payload,
    fee_payload,
    risk_factor_payload,
    seed_minimal_geo,
)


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

    rv3 = client.get(
        f"/api/brokers/counties/{county.id}/cities?page=1&page_size=10"
    )
    assert rv3.status_code == 200
    data3 = rv3.get_json()
    assert any(ct["id"] == city.id for ct in data3)

    rv4 = client.get(f"/api/brokers/cities/{city.id}")
    assert rv4.status_code == 200
    data4 = rv4.get_json()
    assert data4["county"]["id"] == county.id
    assert data4["county"]["country"]["id"] == country.id

    rv5 = client.get(f"/api/brokers/counties/{county.id}")
    assert rv5.status_code == 200
    assert rv5.get_json()["country"]["id"] == country.id

    assert client.get("/api/brokers/cities/999999").status_code == 404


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
    assert rv.status_code == 400


def test_buildings_routes_negative_insured_value_validation(
    client, db_session
):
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
    assert rv_build.status_code == 400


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


def test_admin_brokers_routes_crud_and_activation(client, db_session):
    rv = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code=_uid("BRK"),
            name="Route Broker",
            email=f"broker-{_uid('mail')}@example.test",
            phone="+40700000002",
            commission_percentage=0.01,
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    broker_id = rv.get_json()["id"]

    rv_list = client.get("/api/admin/brokers?page=1&page_size=10")
    assert rv_list.status_code == 200
    assert rv_list.headers.get("X-Total-Count") is not None
    assert rv_list.headers.get("X-Page") == "1"
    assert rv_list.headers.get("X-Page-Size") == "10"
    total = int(rv_list.headers["X-Total-Count"])
    last_page = ((total - 1) // 10) + 1
    rv_last_page = client.get(f"/api/admin/brokers?page={last_page}&page_size=10")
    assert rv_last_page.status_code == 200
    assert any(b["id"] == broker_id for b in rv_last_page.get_json())

    rv_get = client.get(f"/api/admin/brokers/{broker_id}")
    assert rv_get.status_code == 200
    assert rv_get.get_json()["id"] == broker_id

    rv_deact = client.post(f"/api/admin/brokers/{broker_id}/deactivate")
    assert rv_deact.status_code == 200
    assert rv_deact.get_json()["status"] == "inactive"

    rv_act = client.post(f"/api/admin/brokers/{broker_id}/activate")
    assert rv_act.status_code == 200
    assert rv_act.get_json()["status"] == "active"


def test_admin_currencies_routes_crud_and_activation(client, db_session):
    code = _uid("CUR")[:10]
    rv = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code=code,
            name="Route Currency",
            exchange_rate_to_base="4.95",
            is_active=True,
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    currency_id = rv.get_json()["id"]

    rv_list = client.get("/api/admin/currencies?page=1&page_size=10")
    assert rv_list.status_code == 200
    assert rv_list.headers.get("X-Total-Count") is not None
    assert rv_list.headers.get("X-Page") == "1"
    assert rv_list.headers.get("X-Page-Size") == "10"
    total = int(rv_list.headers["X-Total-Count"])
    last_page = ((total - 1) // 10) + 1
    rv_last_page = client.get(
        f"/api/admin/currencies?page={last_page}&page_size=10"
    )
    assert rv_last_page.status_code == 200
    assert any(c["id"] == currency_id for c in rv_last_page.get_json())

    rv_get = client.get(f"/api/admin/currencies/{currency_id}")
    assert rv_get.status_code == 200
    assert rv_get.get_json()["id"] == currency_id

    rv_active = client.get("/api/admin/currencies/active")
    assert rv_active.status_code == 200
    assert any(c["id"] == currency_id for c in rv_active.get_json())

    rv_deact = client.post(f"/api/admin/currencies/{currency_id}/deactivate")
    assert rv_deact.status_code == 200
    assert rv_deact.get_json()["is_active"] is False

    rv_act = client.post(f"/api/admin/currencies/{currency_id}/activate")
    assert rv_act.status_code == 200
    assert rv_act.get_json()["is_active"] is True


def test_admin_fee_configurations_routes(client, db_session):
    rv = client.post(
        "/api/admin/fees",
        json=fee_payload(
            name="Route Fee",
            fee_type="admin_fee",
            percentage="0.10",
            effective_from=date.today() - timedelta(days=1),
            effective_to=date.today() + timedelta(days=30),
            is_active=False,
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    cfg_id = rv.get_json()["id"]

    rv_list = client.get("/api/admin/fees?page=1&page_size=10")
    assert rv_list.status_code == 200
    assert rv_list.headers.get("X-Total-Count") is not None
    assert rv_list.headers.get("X-Page") == "1"
    assert rv_list.headers.get("X-Page-Size") == "10"
    assert any(x["id"] == cfg_id for x in rv_list.get_json())

    rv_get = client.get(f"/api/admin/fees/{cfg_id}")
    assert rv_get.status_code == 200
    assert rv_get.get_json()["id"] == cfg_id

    rv_active = client.get("/api/admin/fees/active")
    assert rv_active.status_code == 200
    active_fees = rv_active.get_json()
    if not active_fees:
        rv_activate_created = client.post(f"/api/admin/fees/{cfg_id}/activate")
        assert rv_activate_created.status_code == 200
        active_id = cfg_id
    else:
        active_id = active_fees[0]["id"]

    rv_deact = client.post(f"/api/admin/fees/{active_id}/deactivate")
    assert rv_deact.status_code == 200

    rv_act = client.post(f"/api/admin/fees/{active_id}/activate")
    assert rv_act.status_code == 200


def test_admin_risk_factors_routes(client, db_session):
    seed_minimal_geo(db_session)
    db_session.commit()

    rv = client.post(
        "/api/admin/risk-factors",
        json=risk_factor_payload(
            level="building_type",
            reference_id="residential",
            adjustment_percentage="0.10",
            is_active=False,
        ),
    )
    assert rv.status_code == 201, rv.get_json()
    created = rv.get_json()
    cfg_id = created["id"]

    rv_list = client.get("/api/admin/risk-factors?page=1&page_size=10")
    assert rv_list.status_code == 200, rv_list.get_json()
    assert rv_list.headers.get("X-Total-Count") is not None
    assert rv_list.headers.get("X-Page") == "1"
    assert rv_list.headers.get("X-Page-Size") == "10"

    items = rv_list.get_json()
    assert any(x["id"] == cfg_id for x in items)

    rv_get = client.get(f"/api/admin/risk-factors/{cfg_id}")
    assert rv_get.status_code == 200, rv_get.get_json()
    assert rv_get.get_json()["id"] == cfg_id

    active_item = next((x for x in items if x.get("is_active") is True), None)

    if active_item:
        active_id = active_item["id"]

        rv_deact = client.post(
            f"/api/admin/risk-factors/{active_id}/deactivate"
        )
        assert rv_deact.status_code == 200, rv_deact.get_json()
        assert rv_deact.get_json()["is_active"] is False

        rv_act = client.post(f"/api/admin/risk-factors/{active_id}/activate")
        assert rv_act.status_code == 200, rv_act.get_json()
        assert rv_act.get_json()["is_active"] is True

    else:
        rv_act = client.post(f"/api/admin/risk-factors/{cfg_id}/activate")
        assert rv_act.status_code in (200, 409), rv_act.get_json()

        if rv_act.status_code == 200:
            assert rv_act.get_json()["is_active"] is True

            rv_deact = client.post(
                f"/api/admin/risk-factors/{cfg_id}/deactivate"
            )
            assert rv_deact.status_code == 200, rv_deact.get_json()
            assert rv_deact.get_json()["is_active"] is False


def test_policies_routes_create_list_get_activate_cancel(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_broker = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code=_uid("BRK"),
            name="Policy Broker",
            email=f"pb-{_uid('mail')}@example.test",
            phone="+40700000001",
            commission_percentage=0.01,
        ),
    )
    assert rv_broker.status_code == 201
    broker_id = rv_broker.get_json()["id"]

    code = _uid("CUR")[:10]
    rv_cur = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code=code,
            name="Policy Currency",
            exchange_rate_to_base="4.95",
            is_active=True,
        ),
    )
    assert rv_cur.status_code == 201
    currency_id = rv_cur.get_json()["id"]

    rv_fee = client.post(
        "/api/admin/fees",
        json=fee_payload(
            name="Policy Fee",
            fee_type="admin_fee",
            percentage="0.10",
            effective_from=date.today() - timedelta(days=1),
            effective_to=date.today() + timedelta(days=365),
            is_active=False,
        ),
    )
    assert rv_fee.status_code == 201

    rv_client = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=_uid("POL-CL"),
            name="Policy Owner",
            email=f"owner-{_uid('mail')}@example.test",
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

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    policy_body = {
        "client_id": client_id,
        "building_id": building_id,
        "broker_id": broker_id,
        "currency_id": currency_id,
        "base_premium": "100.00",
        "start_date": str(start_date),
        "end_date": str(end_date),
    }

    rv_preview = client.post(
        "/api/brokers/policies/preview", json=policy_body
    )
    assert rv_preview.status_code == 200, rv_preview.get_json()
    preview = rv_preview.get_json()
    assert Decimal(preview["broker_percentage"]) == Decimal("0.01")
    assert Decimal(preview["final_premium"]) == (
        Decimal("100.00") * (1 + Decimal(preview["total_percentage"]))
    ).quantize(Decimal("0.01"))

    rv_create = client.post("/api/brokers/policies", json=policy_body)
    assert rv_create.status_code == 201, rv_create.get_json()
    policy_id = rv_create.get_json()["id"]
    assert rv_create.get_json()["status"] == "draft"
    assert rv_create.get_json()["final_premium"] == preview["final_premium"]

    rv_list = client.get("/api/brokers/policies?page=1&pageSize=10")
    assert rv_list.status_code == 200
    assert rv_list.headers.get("X-Total-Count") is not None
    assert rv_list.headers.get("X-Page") == "1"
    assert rv_list.headers.get("X-Page-Size") == "10"
    assert any(p["id"] == policy_id for p in rv_list.get_json())

    rv_get = client.get(f"/api/brokers/policies/{policy_id}")
    assert rv_get.status_code == 200
    assert rv_get.get_json()["id"] == policy_id

    rv_act = client.post(f"/api/brokers/policies/{policy_id}/activate")
    assert rv_act.status_code == 200, rv_act.get_json()
    assert rv_act.get_json()["status"] == "active"
    assert rv_act.get_json()["activated_at"] is not None

    rv_cancel = client.post(
        f"/api/brokers/policies/{policy_id}/cancel",
        json={"reason": "client request"},
    )
    assert rv_cancel.status_code == 200, rv_cancel.get_json()
    assert rv_cancel.get_json()["status"] == "cancelled"
    assert rv_cancel.get_json()["cancelled_at"] is not None
    assert rv_cancel.get_json()["cancellation_reason"] is not None


def test_policy_list_triggers_daily_expiration_sync(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_broker = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code=_uid("BRK"),
            name="Expiry Broker",
            email=f"exp-broker-{_uid('mail')}@example.test",
            phone="+40700000011",
            commission_percentage=0.01,
        ),
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    code = _uid("CUR")[:10]
    rv_cur = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code=code,
            name="Expiry Currency",
            exchange_rate_to_base="4.95",
            is_active=True,
        ),
    )
    assert rv_cur.status_code == 201, rv_cur.get_json()
    currency_id = rv_cur.get_json()["id"]

    rv_client = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=_uid("EXP-CL"),
            name="Expiry Owner",
            email=f"exp-owner-{_uid('mail')}@example.test",
        ),
    )
    assert rv_client.status_code == 201, rv_client.get_json()
    client_id = rv_client.get_json()["id"]

    rv_build = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value="150000"),
    )
    assert rv_build.status_code == 201, rv_build.get_json()
    building_id = rv_build.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv_create = client.post(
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
    assert rv_create.status_code == 201, rv_create.get_json()
    policy_id = rv_create.get_json()["id"]

    rv_act = client.post(f"/api/brokers/policies/{policy_id}/activate")
    assert rv_act.status_code == 200, rv_act.get_json()

    policy = (
        db_session.query(PolicyModel).filter(PolicyModel.id == policy_id).one()
    )
    policy.end_date = date.today() - timedelta(days=1)
    policy.status = PolicyStatus.active

    state = db_session.get(AppStateModel, "last_expire_run_date")
    if state is None:
        state = AppStateModel(
            key="last_expire_run_date",
            value=(date.today() - timedelta(days=1)).isoformat(),
        )
        db_session.add(state)
    else:
        state.value = (date.today() - timedelta(days=1)).isoformat()

    db_session.commit()
    # simulate a new day for this worker too
    client.application.extensions.pop(LAST_SYNC_DAY, None)

    rv_list = client.get(
        "/api/brokers/policies?status=expired&page=1&pageSize=10"
    )
    assert rv_list.status_code == 200, rv_list.get_json()

    items = rv_list.get_json()
    assert any(p["id"] == policy_id for p in items)
