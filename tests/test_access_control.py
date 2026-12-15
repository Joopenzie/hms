"""Characterisation: which role may open which page.

Every protected route redirects to "/login" with the same flash message when the
session is missing or belongs to another role.
"""
import pytest

from helpers import flashes, hashed, location, login

DENIED = ("danger", "You are not authorised to access that! Please login with proper credentials.")

# route -> role that is allowed to open it with GET
GET_ROUTES = {
    "/index": None,  # any logged-in user
    "/CreatePatient": "desk",
    "/DeletePatient": "desk",
    "/SearchPatient": "desk",
    "/UpdatePatient": "desk",
    "/ViewAllPatients": "desk",
    "/FinalBilling": "desk",
    "/GetPatientDetails/Medicine": "pharmacy",
    "/IssueMedicine": "pharmacy",
    "/GetPatientDetails/Diagnostics": "diagnostics",
    "/Diagnostics": "diagnostics",
}
# Routes that only make sense after a previous step; checked for the denial path only.
DENY_ONLY_ROUTES = {
    "/deletepatient2": "desk",
    "/UpdatePatient2": "desk",
    "/medicine_update": "pharmacy",
    "/updatetest": "diagnostics",
}
ROLES = ["desk", "pharmacy", "diagnostics"]
# Since #34 these change data on POST only (GET answers 405), so they are requested with POST.
POST_ONLY = {"/medicine_update", "/updatetest"}


def _request(client, route):
    return client.post(route) if route in POST_ONLY else client.get(route)


@pytest.mark.parametrize("route", sorted({**GET_ROUTES, **DENY_ONLY_ROUTES}))
def test_anonymous_user_is_redirected(client, route):
    response = _request(client, route)
    assert response.status_code == 302
    assert location(response) == "/login"
    assert DENIED in flashes(client.get("/login"))


def test_anonymous_discharge_is_redirected(client, query):
    response = client.post("/Discharge", data={"pid": 1})
    assert response.status_code == 302
    assert query("SELECT status FROM patient_details WHERE id = 1") == [("Admitted",)]


@pytest.mark.parametrize("role", ROLES)
@pytest.mark.parametrize("route,allowed", sorted(GET_ROUTES.items()))
def test_role_matrix(client, role, route, allowed):
    login(client, role)
    response = client.get(route)
    if allowed is None or allowed == role:
        assert response.status_code == 200
    else:
        assert response.status_code == 302
        assert location(response) == "/login"


@pytest.mark.parametrize("route,owner", sorted(DENY_ONLY_ROUTES.items()))
def test_follow_up_routes_deny_other_roles(client, route, owner):
    other = next(r for r in ROLES if r != owner)
    login(client, other)
    response = _request(client, route)
    assert response.status_code == 302


def test_login_suffix_does_not_grant_a_role(client, query):
    """F5 fixed in #12: the role is a column, not the last character of the login.

    Before #12 this test asserted the opposite: 'pharmacistA' got the desk pages.
    """
    query(
        "INSERT INTO user_store (login, password, role) VALUES ('pharmacistA', ?, 'pharmacy_executive')",
        (hashed("Phar@1234P"),),
    )
    client.post("/login", data={"username": "pharmacistA", "password": "Phar@1234P"})
    assert client.get("/CreatePatient").status_code == 302
    assert client.get("/IssueMedicine").status_code == 200


def test_account_without_role_cannot_log_in(client, query):
    query("INSERT INTO user_store (login, password, role) VALUES ('norole01@A', ?, NULL)", (hashed("Nore@1234A"),))
    response = client.post("/login", data={"username": "norole01@A", "password": "Nore@1234A"}, follow_redirects=True)
    assert ("danger", "This account has no role. Ask an administrator to assign one.") in flashes(response)
    with client.session_transaction() as session:
        assert not session.get("user")
    assert client.get("/index").status_code == 302


@pytest.mark.parametrize("role", ["pharmacy", "diagnostics"])
def test_discharge_is_denied_to_other_roles(client, query, role):
    login(client, role)
    response = client.post("/Discharge", data={"pid": 1})
    assert response.status_code == 302
    assert query("SELECT status FROM patient_details WHERE id = 1") == [("Admitted",)]


ROLE_NAME = {"desk": "registration_desk_executive", "pharmacy": "pharmacy_executive",
             "diagnostics": "diagnostic_executive"}
EXPECTED_ROLES = {route: role for route, role in {**GET_ROUTES, **DENY_ONLY_ROUTES}.items()}
EXPECTED_ROLES.update({"/Discharge": "desk", "/logout": None})


def test_every_protected_view_declares_the_tested_roles(app):
    """Each URL except login/static is guarded by @role_required, and the roles it
    declares are the ones this module tests (so no route escapes the matrix)."""
    seen = {}
    for rule in app.url_map.iter_rules():
        if rule.endpoint in ("auth.main", "static", "ops.healthz"):  # public by design
            continue
        view = app.view_functions[rule.endpoint]
        assert hasattr(view, "required_roles"), "%s has no @role_required" % rule.rule
        seen[rule.rule] = set(view.required_roles)
    all_roles = set(ROLE_NAME.values())
    expected = {
        route: all_roles if role is None else {ROLE_NAME[role]} for route, role in EXPECTED_ROLES.items()
    }
    assert seen == expected
