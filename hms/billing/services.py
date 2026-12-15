"""Bill calculation, independent of HTTP and the database (issue #14).

bill = days since admission x room rate
       + sum(medicine unit price x quantity) + sum(test prices)
"""

import datetime
from dataclasses import dataclass

# Daily room rates in rupees, unchanged from the legacy Routes.billing.
ROOM_RATES = {"general ward": 2000, "semi sharing": 4000, "single room": 8000}


class UnknownBedType(ValueError):
    """The bed type has no rate, so the room charges cannot be calculated."""


@dataclass(frozen=True)
class Bill:
    days: int
    rate: int
    room: int
    medicines: int
    tests: int

    @property
    def total(self):
        return self.room + self.medicines + self.tests


def room_rate(bed_type):
    """Daily rate for ``bed_type`` (case-insensitive)."""
    try:
        return ROOM_RATES[bed_type.lower()]
    except (KeyError, AttributeError):
        raise UnknownBedType(bed_type) from None


def calculate_bill(admission_date, bed_type, medicines, tests, today=None):
    """``medicines``: (unit price, quantity) pairs; ``tests``: test prices."""
    today = today or datetime.date.today()
    days = (today - admission_date).days
    rate = room_rate(bed_type)
    return Bill(
        days=days,
        rate=rate,
        room=days * rate,
        medicines=sum(price * quantity for price, quantity in medicines),
        tests=sum(tests),
    )
