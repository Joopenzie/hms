"""Known defects of the legacy system, written as tests of the CORRECT behaviour.

Each test is a strict xfail: it is expected to fail on the legacy code. When the
fix lands, the test passes, pytest reports XPASS(strict) as a failure, and the
marker must be removed in the same PR. That makes "the bug is fixed" a
checked fact instead of a claim. Finding IDs refer to
docs/evidence/baseline/FINDINGS.md; issue numbers to the backlog.
"""
import pytest

from helpers import flashes, hashed, login


# --- F4: module-level shared state. FIXED in #10: per-user state lives in the session ---


def test_views_hold_no_module_level_state():
    """Regression guard for F4: no view may keep per-user data in a module global."""
    import ast
    import inspect

    import importlib
    import pkgutil

    import hms

    for info in pkgutil.walk_packages(hms.__path__, "hms."):
        tree = ast.parse(inspect.getsource(importlib.import_module(info.name)))
        assert not [node.lineno for node in ast.walk(tree) if isinstance(node, ast.Global)], info.name


def test_two_desk_users_update_their_own_patients(make_client, query):
    user1, user2 = make_client(), make_client()
    login(user1, "desk")
    login(user2, "desk2")

    user1.post("/UpdatePatient", data={"patient_id": "1"})  # user 1 opens Alice
    user2.post("/UpdatePatient", data={"patient_id": "2"})  # user 2 opens Bob
    user1.post(
        "/UpdatePatient2",
        data={"patient_name": "Alicia", "patient_age": "41", "date": "2026-01-01",
              "Type_of_bed": "General ward", "address": "Main street 1", "stt": ""},
    )

    assert query("SELECT name FROM patient_details WHERE id = 1") == [("Alicia",)]
    assert query("SELECT name FROM patient_details WHERE id = 2") == [("Bob",)]


def test_two_pharmacists_issue_medicine_to_their_own_patients(make_client, query):
    user1, user2 = make_client(), make_client()
    login(user1, "pharmacy")
    login(user2, "pharmacy2")

    user1.post("/GetPatientDetails/Medicine", data={"patient_id": "1"})
    user1.post("/IssueMedicine", data={"medicine_name": "Paracetamol", "quantity": "5"})
    user2.post("/GetPatientDetails/Medicine", data={"patient_id": "2"})  # resets the shared cart and patient
    user1.get("/medicine_update")

    assert query("SELECT patient_id, medicine_id, medicine_quantity FROM patient__medicine") == [(1, 1, 5)]


def test_medicine_cart_is_private(make_client):
    user1, user2 = make_client(), make_client()
    login(user1, "pharmacy")
    login(user2, "pharmacy2")

    user1.post("/GetPatientDetails/Medicine", data={"patient_id": "1"})
    user1.post("/IssueMedicine", data={"medicine_name": "Amoxicillin", "quantity": "3"})

    assert "<td>Amoxicillin</td>" not in user2.get("/IssueMedicine").get_data(as_text=True)


def test_two_diagnostic_users_record_tests_for_their_own_patients(make_client, query):
    query("INSERT INTO user_store (login, password) VALUES ('diag0002@D', ?)", (hashed("Diag@5678D"),))
    user1, user2 = make_client(), make_client()
    login(user1, "diagnostics")
    user2.post("/login", data={"username": "diag0002@D", "password": "Diag@5678D"})

    user1.post("/GetPatientDetails/Diagnostics", data={"patient_id": "1"})
    user1.post("/Diagnostics", data={"diagnosis": "MRI"})
    user2.post("/GetPatientDetails/Diagnostics", data={"patient_id": "2"})
    user1.get("/updatetest")

    assert query("SELECT patient_id, test_id FROM patient_test") == [(1, 2)]


# --- F18: crash paths (issue #13) ------------------------------------------------


@pytest.mark.xfail(
    reason="F18: unknown bed type leaves `charges` unbound -> HTTP 500 (#13)",
    raises=UnboundLocalError,
    strict=True,
)
def test_billing_with_unknown_bed_type_shows_an_error(client, query):
    query("UPDATE patient_details SET bed_type = 'ICU' WHERE id = 1")
    login(client, "desk")
    response = client.post("/FinalBilling", data={"patient_id": "1"})
    assert response.status_code == 200
    assert any(category == "danger" for category, _ in flashes(response))


@pytest.mark.xfail(
    reason="F18: confirming an empty medicine cart iterates None -> HTTP 500 (#13)",
    raises=TypeError,
    strict=True,
)
def test_confirming_empty_medicine_cart_is_handled(client):
    login(client, "pharmacy")
    response = client.get("/medicine_update")
    assert response.status_code in (200, 302)


@pytest.mark.xfail(
    reason="F18: confirming an empty test cart iterates None -> HTTP 500 (#13)",
    raises=TypeError,
    strict=True,
)
def test_confirming_empty_test_cart_is_handled(client):
    login(client, "diagnostics")
    response = client.get("/updatetest")
    assert response.status_code in (200, 302)


# --- F16: database queried at import time. FIXED in #8 (needed for init-db) ------


def test_new_diagnostic_test_can_be_selected_without_restart(client, query):
    query("INSERT INTO diagnosis (id, test_name, test_amount) VALUES (3, 'X-ray', 400)")
    login(client, "diagnostics")
    client.post("/GetPatientDetails/Diagnostics", data={"patient_id": "1"})
    response = client.post("/Diagnostics", data={"diagnosis": "X-ray"})
    assert ("success", "medicine added") in flashes(response)
