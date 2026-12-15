"""Characterisation: final billing and discharge (US009).

Room rate per day: General ward 2000, Semi sharing 4000, single room 8000.
Bill = days since admission x room rate + sum(medicine price x qty) + sum(test prices).
"""

import re

import pytest

from helpers import flashes, location, login


@pytest.fixture
def desk(client):
    login(client, "desk")
    return client


def amounts(body):
    text = re.sub(r"\s+", " ", body)
    return {
        "days": re.search(r"No\. of days: (\d+)", text).group(1),
        "room": re.search(r"Room Charges: ₹(\d+)", text).group(1),
        "medicines": re.search(r"Bill for Medicines: ₹(\d+)", text).group(1),
        "tests": re.search(r"Bill for Diagnostics: ₹(\d+)", text).group(1),
        "total": re.search(r"Grand Total: ₹(\d+)", text).group(1),
    }


@pytest.mark.parametrize(
    "patient_id,days,room",
    [
        (1, 3, 3 * 2000),  # Alice: General ward, admitted 3 days ago
        (2, 10, 10 * 8000),  # Bob: single room, 10 days
        (3, 5, 5 * 4000),  # Carol: Semi sharing, 5 days (already discharged, still billable)
    ],
)
def test_room_charges(desk, patient_id, days, room):
    response = desk.post("/FinalBilling", data={"patient_id": str(patient_id)})
    assert ("success", "Patient found") in flashes(response)
    assert amounts(response.get_data(as_text=True)) == {
        "days": str(days),
        "room": str(room),
        "medicines": "0",
        "tests": "0",
        "total": str(room),
    }


def test_bill_includes_medicines_and_tests(desk, query):
    query("INSERT INTO patient__medicine (patient_id, medicine_id, medicine_quantity) VALUES (1, 1, 5)")  # 5 x 10
    query("INSERT INTO patient__medicine (patient_id, medicine_id, medicine_quantity) VALUES (1, 2, 2)")  # 2 x 25
    query("INSERT INTO patient_test (patient_id, test_id) VALUES (1, 1)")  # 200
    query("INSERT INTO patient_test (patient_id, test_id) VALUES (1, 2)")  # 3000
    body = desk.post("/FinalBilling", data={"patient_id": "1"}).get_data(as_text=True)
    assert amounts(body) == {"days": "3", "room": "6000", "medicines": "100", "tests": "3200", "total": "9300"}


def test_bill_for_unknown_patient(desk):
    response = desk.post("/FinalBilling", data={"patient_id": "999"})
    assert ("danger", "Patient not found!") in flashes(response)


def test_discharge(desk, query):
    response = desk.post("/Discharge", data={"pid": "1"})
    assert response.status_code == 302
    assert location(response) == "/FinalBilling"
    assert query("SELECT status FROM patient_details WHERE id = 1") == [("Discharged",)]
    assert ("success", "Successfully Discharged the patient!") in flashes(desk.get("/FinalBilling"))


def test_discharge_twice(desk, query):
    desk.post("/Discharge", data={"pid": "3"})  # Carol is already discharged
    assert ("danger", "Patient already Discharged!") in flashes(desk.get("/FinalBilling"))
