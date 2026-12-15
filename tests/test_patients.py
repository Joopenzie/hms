"""Characterisation: patient registration desk (US002-US006).

Note on field names, kept as-is: the "stt" select carries the STATE and the
"state_list" select carries the CITY (templates/create_patient.html).
"""

import datetime

import pytest

from helpers import TODAY, flashes, location, login

ADMITTED = (TODAY - datetime.timedelta(days=1)).isoformat()


def new_patient(**overrides):
    data = {
        "ssn_id": "123456789",
        "patient_name": "Dave",
        "patient_age": "33",
        "date": ADMITTED,
        "Type_of_bed": "Semi sharing",
        "address": "River side 4",
        "stt": "Kerala",
        "state_list": "Kochi",
    }
    data.update(overrides)
    return data


@pytest.fixture
def desk(client):
    login(client, "desk")
    return client


# --- create -------------------------------------------------------------------


def test_create_patient(desk, query):
    response = desk.post("/CreatePatient", data=new_patient())
    assert response.status_code == 200
    assert ("success", "Patient creation initiated successfully") in flashes(response)
    assert query(
        "SELECT name, age, ssn_id, admission_date, bed_type, address, city, state, status"
        " FROM patient_details WHERE ssn_id = '123456789'"
    ) == [("Dave", 33, "123456789", ADMITTED, "Semi sharing", "River side 4", "Kochi", "Kerala", "Admitted")]


def test_create_patient_rejects_duplicate_ssn(desk, query):
    response = desk.post("/CreatePatient", data=new_patient(ssn_id="100000001"))
    assert "Patient with that id already exists!" in response.get_data(as_text=True)
    assert query("SELECT COUNT(*) FROM patient_details WHERE ssn_id = '100000001'") == [(1,)]


@pytest.mark.parametrize(
    "field,value,message",
    [
        ("ssn_id", "12345", "id must be 9 digits long"),
        ("patient_name", "Dave2", "Name cannot contain numbers/ symbols"),
        ("patient_age", "1234", "age should be 1-3 digits long"),
        ("address", "Flat #4", "Address can only contain alphabets, numbers, comma and periods!"),
        ("date", (TODAY + datetime.timedelta(days=1)).isoformat(), "Date of Admission cannot exceed today&#39;s date!"),
    ],
)
def test_create_patient_validation(desk, query, field, value, message):
    response = desk.post("/CreatePatient", data=new_patient(**{field: value}))
    assert message in response.get_data(as_text=True)
    assert query("SELECT COUNT(*) FROM patient_details") == [(3,)]


# --- search and view ----------------------------------------------------------


def test_search_existing_patient(desk):
    response = desk.post("/SearchPatient", data={"patient_id": "1"})
    assert ("success", "patient found") in flashes(response)
    body = response.get_data(as_text=True)
    assert "placeholder='Alice'" in body
    assert "placeholder='100000001'" not in body  # SSN is not shown on the search page


def test_search_unknown_patient(desk):
    response = desk.post("/SearchPatient", data={"patient_id": "999"})
    assert ("danger", "patient not found") in flashes(response)


def test_view_all_lists_admitted_patients_only(desk):
    body = desk.get("/ViewAllPatients").get_data(as_text=True)
    assert "Alice" in body and "Bob" in body
    assert "Carol" not in body  # discharged


# --- update -------------------------------------------------------------------


def update_fields(**overrides):
    data = {
        "patient_name": "Alicia",
        "patient_age": "41",
        "date": ADMITTED,
        "Type_of_bed": "single room",
        "address": "New street 9",
        "stt": "",
    }
    data.update(overrides)
    return data


def test_update_patient_without_changing_state(desk, query):
    found = desk.post("/UpdatePatient", data={"patient_id": "1"})
    assert ("success", "patient found") in flashes(found)

    response = desk.post("/UpdatePatient2", data=update_fields())
    assert response.status_code == 302
    assert location(response) == "/UpdatePatient"
    assert query(
        "SELECT name, age, admission_date, bed_type, address, city, state FROM patient_details WHERE id = 1"
    ) == [("Alicia", 41, ADMITTED, "single room", "New street 9", "Chennai", "Tamil Nadu")]
    assert ("success", "Patient update intiated successfully!") in flashes(desk.get("/UpdatePatient"))


def test_update_patient_with_new_state_and_city(desk, query):
    desk.post("/UpdatePatient", data={"patient_id": "1"})
    desk.post("/UpdatePatient2", data=update_fields(stt="Kerala", state_list="Kochi"))
    assert query("SELECT city, state FROM patient_details WHERE id = 1") == [("Kochi", "Kerala")]


def test_update_patient_state_without_city_is_refused(desk, query):
    desk.post("/UpdatePatient", data={"patient_id": "1"})
    response = desk.post("/UpdatePatient2", data=update_fields(stt="Kerala"))
    assert ("danger", "You have to select city if you change state") in flashes(response)
    assert query("SELECT name FROM patient_details WHERE id = 1") == [("Alice",)]


def test_update_patient_invalid_age(desk, query):
    desk.post("/UpdatePatient", data={"patient_id": "1"})
    response = desk.post("/UpdatePatient2", data=update_fields(patient_age="1234"))
    assert (
        "danger",
        "Please enter AGE in integer format and less than or equal to 3 digits in length!",
    ) in flashes(response)
    assert query("SELECT age FROM patient_details WHERE id = 1") == [(40,)]


def test_update_form_get_without_selected_patient_redirects(desk):
    # Before #14 the view returned None for GET: Flask answered 500.
    response = desk.get("/UpdatePatient2")
    assert response.status_code == 302
    assert location(response) == "/UpdatePatient"


def test_update_without_selected_patient_changes_nothing(desk, query):
    response = desk.post("/UpdatePatient2", data=update_fields())
    assert response.status_code == 302
    assert location(response) == "/UpdatePatient"
    assert ("danger", "Patient not found") in flashes(desk.get("/UpdatePatient"))
    assert query("SELECT name FROM patient_details WHERE id = 1") == [("Alice",)]


def test_invalid_update_for_deleted_patient_redirects(desk, query):
    # Before #14 an invalid form for a patient that no longer exists returned None (500).
    desk.post("/UpdatePatient", data={"patient_id": "1"})
    query("DELETE FROM patient_details WHERE id = 1")
    response = desk.post("/UpdatePatient2", data=update_fields(patient_age="1234"))
    assert response.status_code == 302
    assert location(response) == "/UpdatePatient"


def test_update_unknown_patient(desk):
    response = desk.post("/UpdatePatient", data={"patient_id": "999"})
    assert ("danger", "Patient not found") in flashes(response)


# --- delete -------------------------------------------------------------------


def test_delete_patient(desk, query):
    found = desk.post("/DeletePatient", data={"patient_id": "2"})
    assert ("success", "patient found") in flashes(found)
    response = desk.post("/deletepatient2", data={"submit": "delete"})
    assert response.status_code == 302
    assert location(response) == "/DeletePatient"
    assert query("SELECT COUNT(*) FROM patient_details WHERE id = 2") == [(0,)]
    assert ("success", "patient deleted successfully") in flashes(desk.get("/DeletePatient"))


def test_delete_unknown_patient(desk):
    response = desk.post("/DeletePatient", data={"patient_id": "999"})
    assert ("danger", "patient not found") in flashes(response)


def test_delete_confirmation_needs_post(desk, query):
    desk.post("/DeletePatient", data={"patient_id": "2"})
    response = desk.get("/deletepatient2", follow_redirects=True)
    assert ("danger", "patient delete failed . Please try again") in flashes(response)
    assert query("SELECT COUNT(*) FROM patient_details WHERE id = 2") == [(1,)]


def test_delete_leaves_medicine_and_test_records(desk, query):
    """F17, characterised as-is (Won't fix in this release): no cascade, records orphaned."""
    query("INSERT INTO patient__medicine (patient_id, medicine_id, medicine_quantity) VALUES (2, 1, 3)")
    query("INSERT INTO patient_test (patient_id, test_id) VALUES (2, 1)")
    desk.post("/DeletePatient", data={"patient_id": "2"})
    desk.post("/deletepatient2", data={"submit": "delete"})
    assert query("SELECT COUNT(*) FROM patient__medicine WHERE patient_id = 2") == [(1,)]
    assert query("SELECT COUNT(*) FROM patient_test WHERE patient_id = 2") == [(1,)]
