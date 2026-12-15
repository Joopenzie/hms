"""Characterisation: login, logout and session handling (user story US001)."""

import pytest

from helpers import USERS, flashes, location, login

ROLE_HOME_LINKS = {
    # A link that only the navigation for that role shows (templates/layout.html).
    "desk": b"/CreatePatient",
    "pharmacy": b"/GetPatientDetails/Medicine",
    "diagnostics": b"/GetPatientDetails/Diagnostics",
}


@pytest.mark.parametrize("role", ["desk", "pharmacy", "diagnostics"])
def test_login_succeeds_for_each_role(client, role):
    response = login(client, role)
    assert response.status_code == 200
    assert ("success", "Login successful!") in flashes(response)
    with client.session_transaction() as session:
        assert session["user"] == USERS[role][0]
    assert ROLE_HOME_LINKS[role] in response.data


def test_login_redirects_to_main(client):
    username, password = USERS["desk"]
    response = client.post("/login", data={"username": username, "password": password})
    assert response.status_code == 302
    assert location(response) == "/login"


def test_wrong_password_is_rejected(client):
    response = client.post("/login", data={"username": USERS["desk"][0], "password": "Wrong@123A"})
    assert response.status_code == 200
    assert ("danger", "Invalid credentials!") in flashes(response)
    with client.session_transaction() as session:
        assert not session.get("user")


def test_unknown_user_is_rejected(client):
    response = client.post("/login", data={"username": "nobody01@A", "password": "Desk@1234A"})
    assert ("danger", "Invalid credentials!") in flashes(response)


def test_password_policy_is_enforced_before_lookup(client):
    # pass_val requires a digit, a special character and an upper-case letter.
    response = client.post("/login", data={"username": USERS["desk"][0], "password": "abcdefghij"})
    body = response.get_data(as_text=True)
    assert "password should have atleast 1 numeric and 1 special character" in body
    assert not flashes(response)


def test_short_username_is_rejected(client):
    response = client.post("/login", data={"username": "abc@A", "password": "Desk@1234A"})
    assert "ID should be atleast 8 characters long" in response.get_data(as_text=True)


def test_logged_in_user_sees_index_on_login_page(client):
    login(client, "desk")
    response = client.get("/login")
    assert response.status_code == 200
    assert b"/CreatePatient" in response.data


def test_index_page_for_logged_in_user(client):
    login(client, "desk")
    assert client.get("/index").status_code == 200


def test_logout(client):
    login(client, "desk")
    response = client.get("/logout", follow_redirects=True)
    assert ("success", "Successfully Logged Out!") in flashes(response)
    with client.session_transaction() as session:
        assert session["user"] is None


def test_logout_without_session_is_refused(client):
    response = client.get("/logout")
    assert response.status_code == 302
    assert location(response) == "/login"
