"""Crash paths that returned HTTP 500 (issue #13, finding F18).

The strict-xfail tests in test_known_bugs.py pinned the crashes; these tests
pin the intended handling: a clear message and no change to the database.
"""

import html

from helpers import flashes, login


def test_unknown_bed_type_gives_a_message_not_a_500(client, query):
    query("UPDATE patient_details SET bed_type = 'ICU' WHERE id = 1")
    login(client, "desk")
    response = client.post("/FinalBilling", data={"patient_id": "1"})
    assert response.status_code == 200
    messages = [(category, html.unescape(text)) for category, text in flashes(response)]
    assert ("danger", "Unknown bed type 'ICU': room charges cannot be calculated.") in messages


def test_known_bed_types_still_bill(client):
    login(client, "desk")
    response = client.post("/FinalBilling", data={"patient_id": "2"})  # single room
    assert response.status_code == 200
    assert not [m for c, m in flashes(response) if c == "danger"]


def test_empty_medicine_cart_is_refused_and_nothing_changes(client, query):
    login(client, "pharmacy")
    client.post("/GetPatientDetails/Medicine", data={"patient_id": "1"})
    stock_before = query("SELECT medicine_name, medicine_quantity FROM medicine ORDER BY id")
    response = client.post("/medicine_update", follow_redirects=True)
    assert response.status_code == 200
    assert ("danger", "No medicines selected: add at least one before updating.") in flashes(response)
    assert query("SELECT medicine_name, medicine_quantity FROM medicine ORDER BY id") == stock_before
    assert query("SELECT COUNT(*) FROM patient__medicine") == [(0,)]


def test_medicine_cart_without_a_selected_patient_is_refused(client, query):
    login(client, "pharmacy")
    client.post("/IssueMedicine", data={"medicine_name": "Paracetamol", "quantity": "2"})
    response = client.post("/medicine_update", follow_redirects=True)
    assert ("danger", "No patient selected: search for the patient first.") in flashes(response)
    assert query("SELECT medicine_quantity FROM medicine WHERE medicine_name = 'Paracetamol'") == [(100,)]
    assert query("SELECT COUNT(*) FROM patient__medicine") == [(0,)]


def test_empty_test_cart_is_refused_and_nothing_changes(client, query):
    login(client, "diagnostics")
    client.post("/GetPatientDetails/Diagnostics", data={"patient_id": "1"})
    response = client.post("/updatetest", follow_redirects=True)
    assert response.status_code == 200
    assert ("danger", "No tests selected: add at least one before updating.") in flashes(response)
    assert query("SELECT COUNT(*) FROM patient_test") == [(0,)]


def test_test_cart_without_a_selected_patient_is_refused(client, query):
    login(client, "diagnostics")
    client.post("/Diagnostics", data={"diagnosis": "MRI"})
    response = client.post("/updatetest", follow_redirects=True)
    assert ("danger", "No patient selected: search for the patient first.") in flashes(response)
    assert query("SELECT COUNT(*) FROM patient_test") == [(0,)]
