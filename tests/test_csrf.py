"""CSRF protection (issue #34).

The testing profile switches CSRF off so the characterisation tests can post
forms directly; these tests switch it back on, as in production.
"""
import re
from pathlib import Path

import pytest

from helpers import USERS, flashes

TEMPLATES = Path(__file__).resolve().parents[1] / "hms" / "templates"
TOKEN = re.compile(r'name="csrf_token"[^>]*value="([^"]+)"|value="([^"]+)"[^>]*name="csrf_token"')


@pytest.fixture
def csrf_app(make_app, db_path):
    return make_app(db_path, WTF_CSRF_ENABLED=True)


def _token(html):
    match = TOKEN.search(html)
    assert match, "no csrf_token in page"
    return match.group(1) or match.group(2)


def _post_rules(app):
    return sorted(rule.rule for rule in app.url_map.iter_rules() if "POST" in rule.methods)


def test_every_post_form_in_the_templates_carries_a_token():
    missing = []
    for template in sorted(TEMPLATES.glob("*.html")):
        text = template.read_text(encoding="utf-8")
        for form in re.findall(r"<form\b.*?</form>", text, flags=re.S | re.I):
            if re.search(r'method\s*=\s*["\']?post', form, flags=re.I) and not (
                    "csrf_token()" in form or "hidden_tag()" in form):
                missing.append("%s: %s" % (template.name, form.split(">")[0][:80]))
    assert not missing


def test_post_without_token_is_rejected_on_every_route(csrf_app):
    client = csrf_app.test_client()
    with client.session_transaction() as session:  # logged in, so only CSRF can refuse
        session.update(user=USERS["desk"][0], role="registration_desk_executive")
    for rule in _post_rules(csrf_app):
        assert client.post(rule, data={}).status_code == 400, rule


def test_discharge_works_with_the_token_from_the_page(csrf_app, query):
    client = csrf_app.test_client()
    login_page = client.get("/login").get_data(as_text=True)
    username, password = USERS["desk"]
    client.post("/login", data={"username": username, "password": password,
                                "csrf_token": _token(login_page)})
    bill = client.post("/FinalBilling", data={"patient_id": "1",
                                              "csrf_token": _token(client.get("/FinalBilling").get_data(as_text=True))})
    response = client.post("/Discharge", data={"pid": "1", "csrf_token": _token(bill.get_data(as_text=True))},
                           follow_redirects=True)
    assert ("success", "Successfully Discharged the patient!") in flashes(response)
    assert query("SELECT status FROM patient_details WHERE id = 1") == [("Discharged",)]


@pytest.mark.parametrize("route,role", [("/medicine_update", "pharmacy"), ("/updatetest", "diagnostics")])
def test_state_changing_routes_refuse_get(make_client, query, route, role):
    from helpers import login

    client = make_client()
    login(client, role)
    before = query("SELECT * FROM medicine"), query("SELECT * FROM patient__medicine"), query("SELECT * FROM patient_test")
    assert client.get(route).status_code == 405
    assert (query("SELECT * FROM medicine"), query("SELECT * FROM patient__medicine"),
            query("SELECT * FROM patient_test")) == before
