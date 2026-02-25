from __future__ import annotations

import uuid
from datetime import date, timedelta
from decimal import Decimal

from app.repositories.report_repository import (
    ReportRepository,
    ReportGroupBy,
    ReportFilters,
)
from app.models import PolicyModel, PolicyStatus, CurrencyModel

from tests.helpers import seed_minimal_geo, client_payload, building_payload


def _uid(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def _sum_dec(values):
    total = Decimal("0")
    for v in values:
        total += Decimal(v)
    return total


def test_report_repository_groups_and_sums_by_city_and_currency(
    client, db_session
):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()
    broker_code = _uid("UT-REP-BRK")
    broker_email = f"ut.report.broker-{uuid.uuid4().hex[:8]}@test.com"
    broker_phone = f"+407{uuid.uuid4().int % 10**8:08d}"
    currency_code = f"E{uuid.uuid4().hex[:3].upper()}"
    client1_identifier = _uid("UT-CL")
    client2_identifier = _uid("UT-CL")
    client1_email = f"ut.cl1-{uuid.uuid4().hex[:8]}@test.com"
    client2_email = f"ut.cl2-{uuid.uuid4().hex[:8]}@test.com"

    rv_broker = client.post(
        "/api/admin/brokers",
        json={
            "broker_code": broker_code,
            "name": "UT Report Broker",
            "email": broker_email,
            "phone": broker_phone,
            "commission_percentage": 0.01,
        },
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    rv_cur = client.post(
        "/api/admin/currencies",
        json={
            "code": currency_code,
            "name": "Euro",
            "exchange_rate_to_base": "5.00",
            "is_active": True,
        },
    )
    assert rv_cur.status_code == 201, rv_cur.get_json()
    currency_id = rv_cur.get_json()["id"]

    rv_c1 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=client1_identifier, email=client1_email
        ),
    )
    assert rv_c1.status_code == 201, rv_c1.get_json()
    client1_id = rv_c1.get_json()["id"]

    rv_b1 = client.post(
        f"/api/brokers/clients/{client1_id}/buildings",
        json=building_payload(city.id, insured_value="100000"),
    )
    assert rv_b1.status_code == 201, rv_b1.get_json()
    building1_id = rv_b1.get_json()["id"]

    rv_c2 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier=client2_identifier, email=client2_email
        ),
    )
    assert rv_c2.status_code == 201, rv_c2.get_json()
    client2_id = rv_c2.get_json()["id"]

    rv_b2 = client.post(
        f"/api/brokers/clients/{client2_id}/buildings",
        json=building_payload(city.id, insured_value="110000"),
    )
    assert rv_b2.status_code == 201, rv_b2.get_json()
    building2_id = rv_b2.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv_p1 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client1_id,
            "building_id": building1_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "100.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_p1.status_code == 201, rv_p1.get_json()
    p1_id = rv_p1.get_json()["id"]
    assert (
        client.post(f"/api/brokers/policies/{p1_id}/activate").status_code
        == 200
    )

    rv_p2 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client2_id,
            "building_id": building2_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "120.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_p2.status_code == 201, rv_p2.get_json()
    p2_id = rv_p2.get_json()["id"]
    assert (
        client.post(f"/api/brokers/policies/{p2_id}/activate").status_code
        == 200
    )

    policies = (
        db_session.query(PolicyModel)
        .filter(PolicyModel.id.in_([p1_id, p2_id]))
        .all()
    )
    assert len(policies) == 2
    expected_count = 2
    expected_total_final = _sum_dec([p.final_premium for p in policies])

    eur = (
        db_session.query(CurrencyModel)
        .filter(CurrencyModel.id == currency_id)
        .one()
    )
    expected_total_base = _sum_dec(
        [p.final_premium * eur.exchange_rate_to_base for p in policies]
    )

    repo = ReportRepository(db_session)
    filters = ReportFilters(date_from=start_date, date_to=end_date)
    rows = repo.policy_report(group_by=ReportGroupBy.city, filters=filters)

    row = next(
        (
            r
            for r in rows
            if r["group_name"] == city.name
            and r["currency"] == currency_code
        ),
        None,
    )
    assert row is not None

    assert row["policy_count"] == expected_count
    assert Decimal(str(row["total_final_premium"])) == expected_total_final
    assert (
        Decimal(str(row["total_final_premium_in_base_currency"]))
        == expected_total_base
    )


def test_report_repository_applies_status_and_date_filters(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()
    broker_code = _uid("UT-REP-BRK")
    broker_email = f"ut.report.broker-{uuid.uuid4().hex[:8]}@test.com"
    broker_phone = f"+407{uuid.uuid4().int % 10**8:08d}"
    currency_code = f"R{uuid.uuid4().hex[:3].upper()}"
    client_identifier = _uid("UT-CL")
    client_email = f"ut.cl3-{uuid.uuid4().hex[:8]}@test.com"

    rv_broker = client.post(
        "/api/admin/brokers",
        json={
            "broker_code": broker_code,
            "name": "UT Report Broker",
            "email": broker_email,
            "phone": broker_phone,
            "commission_percentage": 0.01,
        },
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    rv_cur = client.post(
        "/api/admin/currencies",
        json={
            "code": currency_code,
            "name": "Ron",
            "exchange_rate_to_base": "1.00",
            "is_active": True,
        },
    )
    assert rv_cur.status_code == 201, rv_cur.get_json()
    currency_id = rv_cur.get_json()["id"]

    rv_c = client.post(
        "/api/brokers/clients",
        json=client_payload(identifier=client_identifier, email=client_email),
    )
    assert rv_c.status_code == 201, rv_c.get_json()
    client_id = rv_c.get_json()["id"]

    rv_b = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value="100000"),
    )
    assert rv_b.status_code == 201, rv_b.get_json()
    building_id = rv_b.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv_pa = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client_id,
            "building_id": building_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "50.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_pa.status_code == 201, rv_pa.get_json()
    pa_id = rv_pa.get_json()["id"]
    assert (
        client.post(f"/api/brokers/policies/{pa_id}/activate").status_code
        == 200
    )

    rv_pb = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client_id,
            "building_id": building_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "60.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_pb.status_code == 201, rv_pb.get_json()
    pb_id = rv_pb.get_json()["id"]
    assert (
        client.post(f"/api/brokers/policies/{pb_id}/activate").status_code
        == 200
    )
    assert (
        client.post(
            f"/api/brokers/policies/{pb_id}/cancel", json={"reason": "ut"}
        ).status_code
        == 200
    )

    repo = ReportRepository(db_session)

    rows_active = repo.policy_report(
        group_by=ReportGroupBy.city,
        filters=ReportFilters(
            date_from=start_date, date_to=end_date, status=PolicyStatus.active
        ),
    )
    row_active = next(
        (
            r
            for r in rows_active
            if r["group_name"] == city.name
            and r["currency"] == currency_code
        ),
        None,
    )
    assert row_active is not None
    assert row_active["policy_count"] == 1

    outside_from = end_date + timedelta(days=1)
    outside_to = outside_from + timedelta(days=5)
    rows_outside = repo.policy_report(
        group_by=ReportGroupBy.city,
        filters=ReportFilters(date_from=outside_from, date_to=outside_to),
    )
    assert rows_outside == []


def test_report_repository_excludes_policy_ending_after_date_to(
    client, db_session
):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()
    broker_code = _uid("UT-REP-BRK")
    broker_email = f"ut.report.broker-{uuid.uuid4().hex[:8]}@test.com"
    broker_phone = f"+407{uuid.uuid4().int % 10**8:08d}"
    currency_code = f"Y{uuid.uuid4().hex[:3].upper()}"
    client_identifier = _uid("UT-CL")
    client_email = f"ut.cl4-{uuid.uuid4().hex[:8]}@test.com"

    rv_broker = client.post(
        "/api/admin/brokers",
        json={
            "broker_code": broker_code,
            "name": "UT Report Broker",
            "email": broker_email,
            "phone": broker_phone,
            "commission_percentage": 0.01,
        },
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    rv_cur = client.post(
        "/api/admin/currencies",
        json={
            "code": currency_code,
            "name": "Ron Y",
            "exchange_rate_to_base": "1.00",
            "is_active": True,
        },
    )
    assert rv_cur.status_code == 201, rv_cur.get_json()
    currency_id = rv_cur.get_json()["id"]

    rv_c = client.post(
        "/api/brokers/clients",
        json=client_payload(identifier=client_identifier, email=client_email),
    )
    assert rv_c.status_code == 201, rv_c.get_json()
    client_id = rv_c.get_json()["id"]

    rv_b = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value="100000"),
    )
    assert rv_b.status_code == 201, rv_b.get_json()
    building_id = rv_b.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=10)
    outside_end_date = end_date + timedelta(days=5)

    rv_p1 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client_id,
            "building_id": building_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "75.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_p1.status_code == 201, rv_p1.get_json()
    p1_id = rv_p1.get_json()["id"]
    assert (
        client.post(f"/api/brokers/policies/{p1_id}/activate").status_code
        == 200
    )

    rv_p2 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client_id,
            "building_id": building_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "85.00",
            "start_date": str(start_date),
            "end_date": str(outside_end_date),
        },
    )
    assert rv_p2.status_code == 201, rv_p2.get_json()
    p2_id = rv_p2.get_json()["id"]
    assert (
        client.post(f"/api/brokers/policies/{p2_id}/activate").status_code
        == 200
    )

    repo = ReportRepository(db_session)
    rows = repo.policy_report(
        group_by=ReportGroupBy.city,
        filters=ReportFilters(date_from=start_date, date_to=end_date),
    )

    row = next(
        (
            r
            for r in rows
            if r["group_name"] == city.name
            and r["currency"] == currency_code
        ),
        None,
    )
    assert row is not None
    assert row["policy_count"] == 1
