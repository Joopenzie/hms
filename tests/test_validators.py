"""Custom field validators in hms/forms.py (fixed in #20).

Until #20 they inherited from FlaskForm without being forms, and check_med,
pass_val and check_length replaced their default message with the empty one
they were given.
"""

import pytest
from flask_wtf import FlaskForm

from hms.forms import check_alpha, check_length, check_med, pass_val


@pytest.mark.parametrize("validator", [check_alpha, check_med, pass_val, check_length])
def test_validators_are_not_forms(validator):
    assert not issubclass(validator, FlaskForm)


@pytest.mark.parametrize(
    "validator, default",
    [
        (check_alpha(""), "input should contain alphabets only"),
        (check_med(""), "Medicine Unavailable"),
        (pass_val(""), "password criteria not met"),
        (check_length("", min=1, max=3), "input length must be between 1 and 3"),
    ],
)
def test_empty_message_falls_back_to_the_default(validator, default):
    assert validator.message == default


def test_given_message_is_kept():
    assert check_length("age should be 1-3 digits long", min=1, max=3).message == "age should be 1-3 digits long"
