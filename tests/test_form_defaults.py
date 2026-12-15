"""The admission-date default is today's date when the form is built (#44).

Until #44 Patient_create and Patient_update used default=datetime.date.today(),
evaluated once when hms.forms was imported: a long-running server kept
pre-filling its start-up date.
"""

import datetime

import pytest

import hms.forms
from hms.forms import Patient_create, Patient_update

LATER = datetime.date(2031, 5, 17)  # a "today" long after the module was imported


class _FrozenDate(datetime.date):
    @classmethod
    def today(cls):
        return LATER


@pytest.mark.parametrize("form_class", [Patient_create, Patient_update])
def test_admission_date_default_is_computed_per_form(app, monkeypatch, form_class):
    monkeypatch.setattr(hms.forms.datetime, "date", _FrozenDate)
    with app.test_request_context("/"):
        assert form_class().date.data == LATER
