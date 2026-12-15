"""Unit tests for the bill calculation (issue #14): no Flask, no database."""

import datetime

import pytest

from hms.billing.services import ROOM_RATES, Bill, UnknownBedType, calculate_bill, room_rate

TODAY = datetime.date(2026, 12, 15)


@pytest.mark.parametrize(
    "bed_type,rate",
    [
        ("General ward", 2000),
        ("general WARD", 2000),
        ("Semi sharing", 4000),
        ("single room", 8000),
    ],
)
def test_room_rate_ignores_case(bed_type, rate):
    assert room_rate(bed_type) == rate


@pytest.mark.parametrize("bed_type", ["ICU", "", "General  ward", None])
def test_unknown_bed_type_is_an_error(bed_type):
    with pytest.raises(UnknownBedType):
        room_rate(bed_type)


def test_rates_match_the_legacy_tariff():
    assert ROOM_RATES == {"general ward": 2000, "semi sharing": 4000, "single room": 8000}


def test_full_bill():
    bill = calculate_bill(
        TODAY - datetime.timedelta(days=3), "General ward", medicines=[(10, 10)], tests=[200, 3000], today=TODAY
    )
    assert bill == Bill(days=3, rate=2000, room=6000, medicines=100, tests=3200)
    assert bill.total == 9300


@pytest.mark.parametrize("days", [0, 1])
def test_short_stays_are_whole_days(days):
    """The legacy view passed a timedelta: 0 days showed as "0:00:00", 1 day as "1 day, 0:00:00"."""
    bill = calculate_bill(TODAY - datetime.timedelta(days=days), "single room", [], [], today=TODAY)
    assert bill.days == days and isinstance(bill.days, int)
    assert bill.room == days * 8000


def test_no_medicines_or_tests():
    bill = calculate_bill(TODAY - datetime.timedelta(days=2), "Semi sharing", [], [], today=TODAY)
    assert (bill.medicines, bill.tests, bill.total) == (0, 0, 8000)


def test_several_lines_of_the_same_medicine_add_up():
    bill = calculate_bill(TODAY, "General ward", medicines=[(25, 2), (25, 3), (10, 1)], tests=[], today=TODAY)
    assert bill.medicines == 25 * 5 + 10


def test_today_defaults_to_the_current_date():
    bill = calculate_bill(datetime.date.today(), "General ward", [], [])
    assert bill.days == 0


# --- the page: short stays used to show "0:00:00" / "1 day, 0:00:00" ------------
import re  # noqa: E402

from helpers import TODAY as SEED_TODAY, login  # noqa: E402


@pytest.mark.parametrize("days,room", [(0, 0), (1, 2000)])
def test_bill_page_shows_whole_days_for_short_stays(client, query, days, room):
    admitted = (SEED_TODAY - datetime.timedelta(days=days)).isoformat()
    query("UPDATE patient_details SET admission_date = ? WHERE id = 1", (admitted,))  # Alice, General ward
    login(client, "desk")
    text = client.post("/FinalBilling", data={"patient_id": "1"}).get_data(as_text=True)
    assert re.search(r"No\. of days: (\S+)", text).group(1) == str(days)
    assert "0:00:00" not in text and "day," not in text
    assert re.search(r"Grand Total: ₹(\d+)", text).group(1) == str(room)
