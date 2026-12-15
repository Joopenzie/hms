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


@pytest.mark.parametrize("route", sorted({**GET_ROUTES, **DENY_ONLY_ROUTES}))
def test_anonymous_user_is_redirected(client, route):
    response = client.get(route)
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
    response = client.get(route)
    assert response.status_code == 302


def test_role_comes_from_last_character_of_login(client, query):
    """F5, characterised as-is: any login that ends in "A" gets the desk pages.

    Issue #12 replaces this with an explicit role field; this test is then
    rewritten to assert the new rule (the change is part of that issue's scope).
    """
    query("INSERT INTO user_store (login, password) VALUES ('pharmacistA', ?)", (hashed("Phar@1234P"),))
    client.post("/login", data={"username": "pharmacistA", "password": "Phar@1234P"})
    assert client.get("/CreatePatient").status_code == 200
