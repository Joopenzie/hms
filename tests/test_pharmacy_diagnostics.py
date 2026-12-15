"""Characterisation: pharmacy (US007) and diagnostics (US008)."""
import pytest

from helpers import flashes, location, login


@pytest.fixture
def pharmacy(client):
    login(client, "pharmacy")
    return client


@pytest.fixture
def diagnostics(client):
    login(client, "diagnostics")
    return client


# --- pharmacy -----------------------------------------------------------------


def test_find_patient_for_medicines(pharmacy):
    response = pharmacy.post("/GetPatientDetails/Medicine", data={"patient_id": "1"})
    assert ("success", "Patient found!") in flashes(response)
    assert "Alice" in response.get_data(as_text=True)


def test_find_unknown_patient_for_medicines(pharmacy):
    response = pharmacy.post("/GetPatientDetails/Medicine", data={"patient_id": "999"})
    assert ("danger", "patient not found") in flashes(response)


def test_issue_medicine_updates_stock_and_patient_record(pharmacy, query):
    pharmacy.post("/GetPatientDetails/Medicine", data={"patient_id": "1"})
    added = pharmacy.post("/IssueMedicine", data={"medicine_name": "Paracetamol", "quantity": "5"})
    assert ("success", "Medicine Added!") in flashes(added)
    assert "<td>Paracetamol</td>" in added.get_data(as_text=True)  # cart row

    response = pharmacy.post("/medicine_update")
    assert response.status_code == 302
    assert location(response) == "/GetPatientDetails/Medicine"
    assert query("SELECT medicine_quantity FROM medicine WHERE id = 1") == [(95,)]
    assert query("SELECT patient_id, medicine_id, medicine_quantity FROM patient__medicine") == [(1, 1, 5)]


def test_issuing_same_medicine_again_adds_to_patient_quantity(pharmacy, query):
    for _ in range(2):
        pharmacy.post("/GetPatientDetails/Medicine", data={"patient_id": "1"})
        pharmacy.post("/IssueMedicine", data={"medicine_name": "Amoxicillin", "quantity": "2"})
        pharmacy.post("/medicine_update")
    assert query("SELECT medicine_quantity FROM medicine WHERE id = 2") == [(46,)]
    assert query("SELECT medicine_quantity FROM patient__medicine WHERE medicine_id = 2") == [(4,)]


def test_issue_more_than_stock_is_refused(pharmacy, query):
    pharmacy.post("/GetPatientDetails/Medicine", data={"patient_id": "1"})
    response = pharmacy.post("/IssueMedicine", data={"medicine_name": "Paracetamol", "quantity": "1000"})
    assert (
        "Medicine quantity entered is more than available Quantity!. Available Quantity=100"
        in response.get_data(as_text=True)
    )
    assert query("SELECT medicine_quantity FROM medicine WHERE id = 1") == [(100,)]


def test_patient_medicines_are_listed(pharmacy, query):
    query("INSERT INTO patient__medicine (patient_id, medicine_id, medicine_quantity) VALUES (1, 2, 7)")
    body = pharmacy.post("/GetPatientDetails/Medicine", data={"patient_id": "1"}).get_data(as_text=True)
    assert "Amoxicillin" in body


# --- diagnostics --------------------------------------------------------------


def test_find_patient_for_diagnostics(diagnostics):
    response = diagnostics.post("/GetPatientDetails/Diagnostics", data={"patient_id": "1"})
    assert ("success", "patient found") in flashes(response)


def test_find_unknown_patient_for_diagnostics(diagnostics):
    response = diagnostics.post("/GetPatientDetails/Diagnostics", data={"patient_id": "999"})
    assert ("danger", "patient not found") in flashes(response)


def test_add_diagnostic_test(diagnostics, query):
    diagnostics.post("/GetPatientDetails/Diagnostics", data={"patient_id": "1"})
    added = diagnostics.post("/Diagnostics", data={"diagnosis": "MRI"})
    # The legacy message really says "medicine added" on the diagnostics page.
    assert ("success", "medicine added") in flashes(added)
    assert "<td>MRI</td>" in added.get_data(as_text=True)

    response = diagnostics.post("/updatetest")
    assert response.status_code == 302
    assert location(response) == "/GetPatientDetails/Diagnostics"
    assert query("SELECT patient_id, test_id FROM patient_test") == [(1, 2)]
    assert ("success", "Successfully updated") in flashes(diagnostics.get("/GetPatientDetails/Diagnostics"))


def test_past_tests_are_listed(diagnostics, query):
    query("INSERT INTO patient_test (patient_id, test_id) VALUES (1, 1)")
    body = diagnostics.post("/GetPatientDetails/Diagnostics", data={"patient_id": "1"}).get_data(as_text=True)
    assert "blood test" in body
