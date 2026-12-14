from datetime import date, timedelta

from app.models import AppStateModel

SYNC_KEY = "last_expire_run_date"


def _set_last_sync(db_session, day: date) -> None:
    state = db_session.get(AppStateModel, SYNC_KEY)
    if state is None:
        db_session.add(AppStateModel(key=SYNC_KEY, value=day.isoformat()))
    else:
        state.value = day.isoformat()
    db_session.commit()


def test_list_rejects_non_integer_page(client, db_session):
    rv = client.get("/api/brokers/clients?page=abc")
    assert rv.status_code == 400
    assert "page" in rv.get_json()["errors"]["query"]


def test_policy_list_rejects_non_integer_client_id(client, db_session):
    rv = client.get("/api/brokers/policies?clientId=x")
    assert rv.status_code == 400
    assert "clientId" in rv.get_json()["errors"]["query"]


def test_active_fees_rejects_invalid_date(client, db_session):
    rv = client.get("/api/admin/fees/active?at_date=not-a-date")
    assert rv.status_code == 400
    assert "at_date" in rv.get_json()["errors"]["query"]


def test_list_sets_pagination_headers_from_defaults(client, db_session):
    rv = client.get("/api/brokers/countries")
    assert rv.status_code == 200
    assert rv.headers["X-Page"] == "1"
    assert rv.headers["X-Page-Size"] == "100"
    assert "X-Total-Count" in rv.headers


def test_api_request_runs_daily_expiration_sync(client, db_session):
    _set_last_sync(db_session, date.today() - timedelta(days=1))

    rv = client.get("/api/brokers/countries")
    assert rv.status_code == 200

    db_session.expire_all()
    state = db_session.get(AppStateModel, SYNC_KEY)
    assert state.value == date.today().isoformat()


def test_expire_policies_command(app, db_session):
    _set_last_sync(db_session, date.today() - timedelta(days=1))

    result = app.test_cli_runner().invoke(args=["expire-policies"])

    assert result.exit_code == 0, result.output
    assert "Expired" in result.output
    db_session.expire_all()
    state = db_session.get(AppStateModel, SYNC_KEY)
    assert state.value == date.today().isoformat()
