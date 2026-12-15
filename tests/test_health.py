"""Health endpoint for the container healthcheck (issue #17)."""


def test_healthz_reports_ok_without_login(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "database": "ok"}


def test_healthz_reports_a_missing_schema(make_app, tmp_path):
    app = make_app(tmp_path / "empty.db")  # no tables: init-db has not run
    response = app.test_client().get("/healthz")
    assert response.status_code == 503
    assert response.get_json() == {"status": "error", "database": "unavailable"}


def test_healthz_does_not_leak_details(make_app, tmp_path):
    body = make_app(tmp_path / "empty.db").test_client().get("/healthz").get_data(as_text=True)
    assert "user_store" not in body and "sqlite" not in body.lower()
