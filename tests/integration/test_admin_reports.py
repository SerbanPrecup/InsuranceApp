from datetime import date, timedelta
from tests.helpers import (
    broker_payload,
    building_payload,
    client_payload,
    currency_payload,
    seed_minimal_geo,
)
from decimal import Decimal
from app.models import (
    AppStateModel,
    CurrencyModel,
    PolicyModel,
    PolicyStatus,
)
from app.utils.expiration_sync import LAST_SYNC_DAY


def test_admin_reports_by_city_basic(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_broker = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="REP-BRK-01",
            name="Report Broker",
            email="report@test.com",
            phone="+40700000019",
            commission_percentage=0.01,
        ),
    )
    assert rv_broker.status_code == 201
    broker_id = rv_broker.get_json()["id"]

    rv_cur = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code="EUR",
            name="Euro",
            exchange_rate_to_base="5.00",
            is_active=True,
        ),
    )
    assert rv_cur.status_code == 201
    currency_id = rv_cur.get_json()["id"]

    rv_client = client.post(
        "/api/brokers/clients",
        json=client_payload(identifier="REP-CL-01"),
    )
    assert rv_client.status_code == 201
    client_id = rv_client.get_json()["id"]

    rv_build = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value="100000"),
    )
    assert rv_build.status_code == 201
    building_id = rv_build.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv_policy = client.post(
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
    assert rv_policy.status_code == 201
    policy_id = rv_policy.get_json()["id"]

    rv_activate = client.post(f"/api/brokers/policies/{policy_id}/activate")
    assert rv_activate.status_code == 200

    rv_report = client.get(
        f"/api/admin/reports/policies/by-city?"
        f"from={start_date}&to={end_date}"
    )

    assert rv_report.status_code == 200
    rows = rv_report.get_json()

    assert isinstance(rows, list)
    assert len(rows) >= 1

    row = rows[0]

    assert row["group_name"] == city.name
    assert row["policy_count"] == 1

    assert row["total_final_premium"] is not None
    assert row["total_final_premium_in_base_currency"] is not None


def test_admin_reports_by_broker_basic(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_broker = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="REP-BRK-02",
            name="Report Broker",
            email="reporbroker@test.com",
            phone="+40701000019",
            commission_percentage=0.01,
        ),
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    rv_cur = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code="USD",
            name="Dollar",
            exchange_rate_to_base="4.87",
            is_active=True,
        ),
    )
    assert rv_cur.status_code == 201, rv_cur.get_json()
    currency_id = rv_cur.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv_client = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier="REP-CL-02",
            email="client2test@test.broker",
        ),
    )
    assert rv_client.status_code == 201, rv_client.get_json()
    client_id = rv_client.get_json()["id"]

    rv_build = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value="100000"),
    )
    assert rv_build.status_code == 201, rv_build.get_json()
    building_id = rv_build.get_json()["id"]

    rv_pol = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client_id,
            "building_id": building_id,
            "broker_id": broker_id,
            "currency_id": currency_id,
            "base_premium": "120.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_pol.status_code == 201, rv_pol.get_json()
    pol_id = rv_pol.get_json()["id"]
    rv_act = client.post(f"/api/brokers/policies/{pol_id}/activate")
    assert rv_act.status_code == 200, rv_act.get_json()

    rv_report = client.get(
        f"/api/admin/reports/policies/by-broker?"
        f"from={start_date}&to={end_date}"
    )
    assert rv_report.status_code == 200
    rows = rv_report.get_json()
    row = next((r for r in rows if r["group_key"] == broker_id), None)

    assert row is not None
    assert row["policy_count"] >= 1
    assert row["group_name"] == "Report Broker (REP-BRK-02)"


def test_admin_reports_by_city_with_filters(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_broker = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="REP-BRK-03",
            name="Report Broker",
            email="brokerfilters@example.test",
            phone="+40700012019",
            commission_percentage=0.01,
        ),
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    chf_code = "CHF"
    ron_code = "RON"

    rv_cur_chf = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code=chf_code,
            name="Swiss Franc",
            exchange_rate_to_base="5.57",
            is_active=True,
        ),
    )
    assert rv_cur_chf.status_code == 201, rv_cur_chf.get_json()
    chf_id = rv_cur_chf.get_json()["id"]

    rv_cur_ron = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code=ron_code,
            name="Ron",
            exchange_rate_to_base="1.00",
            is_active=True,
        ),
    )
    assert rv_cur_ron.status_code == 201, rv_cur_ron.get_json()
    ron_id = rv_cur_ron.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv_client1 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier="REP-CL-03",
            email="client3test@test.broker",
        ),
    )
    assert rv_client1.status_code == 201, rv_client1.get_json()
    client1_id = rv_client1.get_json()["id"]

    rv_b1 = client.post(
        f"/api/brokers/clients/{client1_id}/buildings",
        json=building_payload(city.id, insured_value="100000"),
    )
    assert rv_b1.status_code == 201, rv_b1.get_json()
    building1_id = rv_b1.get_json()["id"]

    rv_pol1 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client1_id,
            "building_id": building1_id,
            "broker_id": broker_id,
            "currency_id": chf_id,
            "base_premium": "100.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_pol1.status_code == 201, rv_pol1.get_json()
    pol1_id = rv_pol1.get_json()["id"]

    rv_act1 = client.post(f"/api/brokers/policies/{pol1_id}/activate")
    assert rv_act1.status_code == 200, rv_act1.get_json()

    rv_client2 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier="REP-CL-04",
            email="client4test@test.broker",
        ),
    )
    assert rv_client2.status_code == 201, rv_client2.get_json()
    client2_id = rv_client2.get_json()["id"]

    rv_b2 = client.post(
        f"/api/brokers/clients/{client2_id}/buildings",
        json=building_payload(city.id, insured_value="120000"),
    )
    assert rv_b2.status_code == 201, rv_b2.get_json()
    building2_id = rv_b2.get_json()["id"]

    rv_pol2 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client2_id,
            "building_id": building2_id,
            "broker_id": broker_id,
            "currency_id": ron_id,
            "base_premium": "150.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_pol2.status_code == 201, rv_pol2.get_json()
    pol2_id = rv_pol2.get_json()["id"]

    rv_act2 = client.post(f"/api/brokers/policies/{pol2_id}/activate")
    assert rv_act2.status_code == 200, rv_act2.get_json()

    rv_client3 = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier="REP-CL-05",
            email="client5test@test.broker",
        ),
    )
    assert rv_client3.status_code == 201, rv_client3.get_json()
    client3_id = rv_client3.get_json()["id"]

    rv_b3 = client.post(
        f"/api/brokers/clients/{client3_id}/buildings",
        json=building_payload(city.id, insured_value="300000"),
    )
    assert rv_b3.status_code == 201, rv_b3.get_json()
    building3_id = rv_b3.get_json()["id"]

    rv_pol3 = client.post(
        "/api/brokers/policies",
        json={
            "client_id": client3_id,
            "building_id": building3_id,
            "broker_id": broker_id,
            "currency_id": chf_id,
            "base_premium": "50.00",
            "start_date": str(start_date),
            "end_date": str(end_date),
        },
    )
    assert rv_pol3.status_code == 201, rv_pol3.get_json()
    pol3_id = rv_pol3.get_json()["id"]

    rv_act3 = client.post(f"/api/brokers/policies/{pol3_id}/activate")
    assert rv_act3.status_code == 200, rv_act3.get_json()

    rv_cancel3 = client.post(
        f"/api/brokers/policies/{pol3_id}/cancel",
        json={"reason": "test"},
    )
    assert rv_cancel3.status_code == 200, rv_cancel3.get_json()

    rv_report = client.get(
        f"/api/admin/reports/policies/by-city?from={start_date}&to={end_date}"
    )
    assert rv_report.status_code == 200, rv_report.get_json()

    rows = rv_report.get_json()
    assert isinstance(rows, list)

    row_chf = _find_row(rows, group_name=city.name, currency=chf_code)
    row_ron = _find_row(rows, group_name=city.name, currency=ron_code)

    assert row_chf is not None
    assert row_ron is not None

    assert row_chf["policy_count"] >= 1
    assert row_ron["policy_count"] >= 1

    rv_active_chf = client.get(
        f"/api/admin/reports/policies/by-city?from={start_date}&to={end_date}"
        f"&status=active&currency={chf_code}"
    )
    assert rv_active_chf.status_code == 200, rv_active_chf.get_json()
    rows_active_chf = rv_active_chf.get_json()

    row_active_chf = _find_row(
        rows_active_chf, group_name=city.name, currency=chf_code
    )
    assert row_active_chf is not None
    assert row_active_chf["policy_count"] == 1

    rv_cancelled_chf = client.get(
        f"/api/admin/reports/policies/by-city?from={start_date}&to={end_date}"
        f"&status=cancelled&currency={chf_code}"
    )
    assert rv_cancelled_chf.status_code == 200, rv_cancelled_chf.get_json()
    rows_cancelled_chf = rv_cancelled_chf.get_json()

    row_cancelled_chf = _find_row(
        rows_cancelled_chf, group_name=city.name, currency=chf_code
    )
    assert row_cancelled_chf is not None
    assert row_cancelled_chf["policy_count"] == 1

    outside_from = end_date + timedelta(days=1)
    outside_to = outside_from + timedelta(days=10)

    rv_outside = client.get(
        "/api/admin/reports/policies/by-city?"
        f"from={outside_from}&to={outside_to}"
    )
    assert rv_outside.status_code == 200, rv_outside.get_json()
    assert rv_outside.get_json() == []


def test_admin_reports_by_city_filters_by_building_type(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_broker = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="REP-BT-BRK-01",
            name="Report Building Type Broker",
            email="report.btype.broker@test.com",
            phone="+40700000319",
            commission_percentage=0.01,
        ),
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    rv_cur = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code="BTYPEEUR",
            name="Building Type Eur",
            exchange_rate_to_base="5.00",
            is_active=True,
        ),
    )
    assert rv_cur.status_code == 201, rv_cur.get_json()
    currency_id = rv_cur.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    def _create_client_building_policy(
        *, identifier: str, email: str, building_type: str, base_premium: str
    ):
        rv_client = client.post(
            "/api/brokers/clients",
            json=client_payload(identifier=identifier, email=email),
        )
        assert rv_client.status_code == 201, rv_client.get_json()
        client_id = rv_client.get_json()["id"]

        rv_build = client.post(
            f"/api/brokers/clients/{client_id}/buildings",
            json=building_payload(
                city.id,
                building_type=building_type,
                insured_value="100000",
            ),
        )
        assert rv_build.status_code == 201, rv_build.get_json()
        building_id = rv_build.get_json()["id"]

        rv_policy = client.post(
            "/api/brokers/policies",
            json={
                "client_id": client_id,
                "building_id": building_id,
                "broker_id": broker_id,
                "currency_id": currency_id,
                "base_premium": base_premium,
                "start_date": str(start_date),
                "end_date": str(end_date),
            },
        )
        assert rv_policy.status_code == 201, rv_policy.get_json()
        policy_id = rv_policy.get_json()["id"]

        rv_activate = client.post(
            f"/api/brokers/policies/{policy_id}/activate"
        )
        assert rv_activate.status_code == 200, rv_activate.get_json()

    _create_client_building_policy(
        identifier="REP-BT-CL-01",
        email="rep.bt.cl1@test.broker",
        building_type="residential",
        base_premium="100.00",
    )
    _create_client_building_policy(
        identifier="REP-BT-CL-02",
        email="rep.bt.cl2@test.broker",
        building_type="office",
        base_premium="150.00",
    )

    rv_report_residential = client.get(
        f"/api/admin/reports/policies/by-city?from={start_date}&to={end_date}"
        "&status=active&buildingType=residential"
    )
    assert (
        rv_report_residential.status_code == 200
    ), rv_report_residential.get_json()

    rows_residential = rv_report_residential.get_json()
    row_residential = _find_row(
        rows_residential, group_name=city.name, currency="BTYPEEUR"
    )
    assert row_residential is not None
    assert row_residential["policy_count"] == 1

    rv_report_office = client.get(
        f"/api/admin/reports/policies/by-city?from={start_date}&to={end_date}"
        "&status=active&buildingType=office"
    )
    assert rv_report_office.status_code == 200, rv_report_office.get_json()

    rows_office = rv_report_office.get_json()
    row_office = _find_row(
        rows_office, group_name=city.name, currency="BTYPEEUR"
    )
    assert row_office is not None
    assert row_office["policy_count"] == 1


def _find_row(rows, *, group_key=None, group_name=None, currency: str):
    return next(
        (
            r
            for r in rows
            if (group_key is None or r.get("group_key") == group_key)
            and (group_name is None or r.get("group_name") == group_name)
            and r.get("currency") == currency
        ),
        None,
    )


def _sum_dec(values):
    total = Decimal("0")
    for v in values:
        total += Decimal(str(v))
    return total


def test_admin_reports_by_city_and_by_broker_counts_totals_and_filters(
    client, db_session
):
    _, _, city1 = seed_minimal_geo(db_session)

    county = city1.county
    CityModel = type(city1)
    city2 = CityModel(name=f"{city1.name}-2", county_id=county.id)
    db_session.add(city2)
    db_session.commit()

    rv_b1 = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="REP-MX-BRK-01",
            name="Matrix Broker 1",
            email="mx.b1@test.com",
            phone="+40700000101",
            commission_percentage=0.01,
        ),
    )
    assert rv_b1.status_code == 201, rv_b1.get_json()
    broker1_id = rv_b1.get_json()["id"]

    rv_b2 = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="REP-MX-BRK-02",
            name="Matrix Broker 2",
            email="mx.b2@test.com",
            phone="+40700000102",
            commission_percentage=0.01,
        ),
    )
    assert rv_b2.status_code == 201, rv_b2.get_json()
    broker2_id = rv_b2.get_json()["id"]

    rv_chf = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code="CHFSWS",
            name="Swiss Franc",
            exchange_rate_to_base="5.57",
            is_active=True,
        ),
    )
    assert rv_chf.status_code == 201, rv_chf.get_json()
    chf_id = rv_chf.get_json()["id"]

    rv_ron = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code="RONLEU",
            name="Ron",
            exchange_rate_to_base="1.00",
            is_active=True,
        ),
    )
    assert rv_ron.status_code == 201, rv_ron.get_json()
    ron_id = rv_ron.get_json()["id"]

    def mk_client_build(
        city_id: int, ident: str, email: str, insured_value: str
    ):
        rv_c = client.post(
            "/api/brokers/clients",
            json=client_payload(identifier=ident, email=email),
        )
        assert rv_c.status_code == 201, rv_c.get_json()
        cid = rv_c.get_json()["id"]

        rv_b = client.post(
            f"/api/brokers/clients/{cid}/buildings",
            json=building_payload(city_id, insured_value=insured_value),
        )
        assert rv_b.status_code == 201, rv_b.get_json()
        bid = rv_b.get_json()["id"]
        return cid, bid

    c1_id, b1_id = mk_client_build(
        city1.id, "REP-MX-CL-01", "mx.cl1@test.com", "100000"
    )
    c2_id, b2_id = mk_client_build(
        city1.id, "REP-MX-CL-02", "mx.cl2@test.com", "110000"
    )
    c3_id, b3_id = mk_client_build(
        city2.id, "REP-MX-CL-03", "mx.cl3@test.com", "120000"
    )
    c4_id, b4_id = mk_client_build(
        city2.id, "REP-MX-CL-04", "mx.cl4@test.com", "130000"
    )

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    def mk_policy_activate(
        *, client_id, building_id, broker_id, currency_id, base_premium: str
    ):
        rv_p = client.post(
            "/api/brokers/policies",
            json={
                "client_id": client_id,
                "building_id": building_id,
                "broker_id": broker_id,
                "currency_id": currency_id,
                "base_premium": base_premium,
                "start_date": str(start_date),
                "end_date": str(end_date),
            },
        )
        assert rv_p.status_code == 201, rv_p.get_json()
        pid = rv_p.get_json()["id"]

        rv_act = client.post(f"/api/brokers/policies/{pid}/activate")
        assert rv_act.status_code == 200, rv_act.get_json()
        return pid

    p1 = mk_policy_activate(
        client_id=c1_id,
        building_id=b1_id,
        broker_id=broker1_id,
        currency_id=chf_id,
        base_premium="100.00",
    )
    p2 = mk_policy_activate(
        client_id=c2_id,
        building_id=b2_id,
        broker_id=broker2_id,
        currency_id=chf_id,
        base_premium="120.00",
    )
    rv_cancel = client.post(
        f"/api/brokers/policies/{p2}/cancel", json={"reason": "matrix"}
    )
    assert rv_cancel.status_code == 200, rv_cancel.get_json()

    p3 = mk_policy_activate(
        client_id=c3_id,
        building_id=b3_id,
        broker_id=broker1_id,
        currency_id=ron_id,
        base_premium="130.00",
    )
    p4 = mk_policy_activate(
        client_id=c4_id,
        building_id=b4_id,
        broker_id=broker2_id,
        currency_id=ron_id,
        base_premium="140.00",
    )

    policy_ids = [p1, p2, p3, p4]

    policies = (
        db_session.query(PolicyModel)
        .filter(PolicyModel.id.in_(policy_ids))
        .all()
    )
    assert len(policies) == 4

    cur_chf = (
        db_session.query(CurrencyModel)
        .filter(CurrencyModel.id == chf_id)
        .one()
    )
    cur_ron = (
        db_session.query(CurrencyModel)
        .filter(CurrencyModel.id == ron_id)
        .one()
    )

    def expected_for_subset(subset_ids):
        ps = [p for p in policies if p.id in subset_ids]
        total_final = _sum_dec([p.final_premium for p in ps])
        total_base = Decimal("0")
        for p in ps:
            if p.currency_id == chf_id:
                total_base += Decimal(str(p.final_premium)) * Decimal(
                    str(cur_chf.exchange_rate_to_base)
                )
            elif p.currency_id == ron_id:
                total_base += Decimal(str(p.final_premium)) * Decimal(
                    str(cur_ron.exchange_rate_to_base)
                )
        return len(ps), total_final, total_base

    rv_city = client.get(
        "/api/admin/reports/policies/by-city?"
        f"from={start_date}&to={end_date}&status=active"
    )
    assert rv_city.status_code == 200, rv_city.get_json()
    rows_city = rv_city.get_json()
    assert isinstance(rows_city, list)

    row_city1_chf = _find_row(
        rows_city, group_name=city1.name, currency="CHFSWS"
    )
    assert row_city1_chf is not None
    exp_cnt, exp_total, exp_base = expected_for_subset([p1])

    assert row_city1_chf["policy_count"] == exp_cnt
    assert Decimal(str(row_city1_chf["total_final_premium"])) == exp_total
    assert (
        Decimal(str(row_city1_chf["total_final_premium_in_base_currency"]))
        == exp_base
    )

    row_city2_ron = _find_row(
        rows_city, group_name=city2.name, currency="RONLEU"
    )
    assert row_city2_ron is not None
    exp_cnt, exp_total, exp_base = expected_for_subset([p3, p4])
    assert row_city2_ron["policy_count"] == exp_cnt
    assert Decimal(str(row_city2_ron["total_final_premium"])) == exp_total
    assert (
        Decimal(str(row_city2_ron["total_final_premium_in_base_currency"]))
        == exp_base
    )

    rv_broker = client.get(
        "/api/admin/reports/policies/by-broker?"
        f"from={start_date}&to={end_date}&status=active"
    )
    assert rv_broker.status_code == 200, rv_broker.get_json()
    rows_broker = rv_broker.get_json()
    assert isinstance(rows_broker, list)

    row_b1_chf = _find_row(
        rows_broker, group_key=broker1_id, currency="CHFSWS"
    )
    assert row_b1_chf is not None
    exp_cnt, exp_total, exp_base = expected_for_subset([p1])
    assert row_b1_chf["policy_count"] == exp_cnt
    assert Decimal(str(row_b1_chf["total_final_premium"])) == exp_total
    assert (
        Decimal(str(row_b1_chf["total_final_premium_in_base_currency"]))
        == exp_base
    )

    row_b1_ron = _find_row(
        rows_broker, group_key=broker1_id, currency="RONLEU"
    )
    assert row_b1_ron is not None
    exp_cnt, exp_total, exp_base = expected_for_subset([p3])
    assert row_b1_ron["policy_count"] == exp_cnt
    assert Decimal(str(row_b1_ron["total_final_premium"])) == exp_total
    assert (
        Decimal(str(row_b1_ron["total_final_premium_in_base_currency"]))
        == exp_base
    )

    row_b2_chf = _find_row(
        rows_broker, group_key=broker2_id, currency="CHFSWS"
    )
    assert row_b2_chf is None
    row_b2_ron = _find_row(
        rows_broker, group_key=broker2_id, currency="RONLEU"
    )
    assert row_b2_ron is not None
    exp_cnt, exp_total, exp_base = expected_for_subset([p4])
    assert row_b2_ron["policy_count"] == exp_cnt
    assert Decimal(str(row_b2_ron["total_final_premium"])) == exp_total
    assert (
        Decimal(str(row_b2_ron["total_final_premium_in_base_currency"]))
        == exp_base
    )

    rv_active_chf = client.get(
        f"/api/admin/reports/policies/by-city?from={start_date}&to={end_date}"
        f"&status=active&currency=CHFSWS"
    )
    assert rv_active_chf.status_code == 200, rv_active_chf.get_json()
    rows_active_chf = rv_active_chf.get_json()
    row_active_chf_city1 = _find_row(
        rows_active_chf, group_name=city1.name, currency="CHFSWS"
    )
    assert row_active_chf_city1 is not None
    exp_cnt, exp_total, exp_base = expected_for_subset([p1])
    assert row_active_chf_city1["policy_count"] == exp_cnt
    assert (
        Decimal(str(row_active_chf_city1["total_final_premium"])) == exp_total
    )
    assert (
        Decimal(
            str(row_active_chf_city1["total_final_premium_in_base_currency"])
        )
        == exp_base
    )

    rv_cancelled_chf = client.get(
        f"/api/admin/reports/policies/by-city?from={start_date}&to={end_date}"
        f"&status=cancelled&currency=CHFSWS"
    )
    assert rv_cancelled_chf.status_code == 200, rv_cancelled_chf.get_json()
    rows_cancelled_chf = rv_cancelled_chf.get_json()
    row_cancelled_chf_city1 = _find_row(
        rows_cancelled_chf, group_name=city1.name, currency="CHFSWS"
    )
    assert row_cancelled_chf_city1 is not None
    exp_cnt, exp_total, exp_base = expected_for_subset([p2])
    assert row_cancelled_chf_city1["policy_count"] == exp_cnt
    assert (
        Decimal(str(row_cancelled_chf_city1["total_final_premium"]))
        == exp_total
    )
    assert (
        Decimal(
            str(
                row_cancelled_chf_city1["total_final_premium_in_base_currency"]
            )
        )
        == exp_base
    )

    outside_from = end_date + timedelta(days=1)
    outside_to = outside_from + timedelta(days=10)
    rv_outside = client.get(
        "/api/admin/reports/policies/by-city?"
        f"from={outside_from}&to={outside_to}"
    )
    assert rv_outside.status_code == 200, rv_outside.get_json()
    assert rv_outside.get_json() == []


def test_admin_report_triggers_daily_expiration_sync(client, db_session):
    _, _, city = seed_minimal_geo(db_session)
    db_session.commit()

    rv_broker = client.post(
        "/api/admin/brokers",
        json=broker_payload(
            broker_code="REP-EXP-BRK-01",
            name="Report Expiry Broker",
            email="rep.expiry.broker@test.com",
            phone="+40700000091",
            commission_percentage=0.01,
        ),
    )
    assert rv_broker.status_code == 201, rv_broker.get_json()
    broker_id = rv_broker.get_json()["id"]

    rv_cur = client.post(
        "/api/admin/currencies",
        json=currency_payload(
            code="EXREUR",
            name="Exp Report Eur",
            exchange_rate_to_base="5.00",
            is_active=True,
        ),
    )
    assert rv_cur.status_code == 201, rv_cur.get_json()
    currency_id = rv_cur.get_json()["id"]

    rv_client = client.post(
        "/api/brokers/clients",
        json=client_payload(
            identifier="REP-EXP-CL-01",
            email="rep-exp-cl-01@example.test",
        ),
    )
    assert rv_client.status_code == 201, rv_client.get_json()
    client_id = rv_client.get_json()["id"]

    rv_build = client.post(
        f"/api/brokers/clients/{client_id}/buildings",
        json=building_payload(city.id, insured_value="100000"),
    )
    assert rv_build.status_code == 201, rv_build.get_json()
    building_id = rv_build.get_json()["id"]

    start_date = date.today() + timedelta(days=1)
    end_date = start_date + timedelta(days=30)

    rv_policy = client.post(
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
    assert rv_policy.status_code == 201, rv_policy.get_json()
    policy_id = rv_policy.get_json()["id"]

    rv_activate = client.post(f"/api/brokers/policies/{policy_id}/activate")
    assert rv_activate.status_code == 200, rv_activate.get_json()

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

    rv_report = client.get(
        "/api/admin/reports/policies/by-city?"
        f"from={start_date}&to={end_date}&status=expired"
    )
    assert rv_report.status_code == 200, rv_report.get_json()

    rows = rv_report.get_json()
    row = _find_row(rows, group_name=city.name, currency="EXREUR")
    assert row is not None
    assert row["policy_count"] >= 1
