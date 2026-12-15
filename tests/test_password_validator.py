"""Characterisation of the login form's password validator (forms.pass_val).

Written before pass_val was simplified in #14 (CC 11): the messages and the
order in which the rules are checked must not change.
"""
from types import SimpleNamespace

import pytest
from wtforms.validators import ValidationError

from hms.forms import pass_val

CRITERIA = "criteria message"


@pytest.mark.parametrize(
    "password, message",
    [
        ("Abc1!xyz 9", "Space not allowed in passwords"),
        (" ", "Space not allowed in passwords"),
        ("abcdefg1!x", CRITERIA),            # no upper-case letter
        ("Abcdefgh!x", CRITERIA),            # no digit
        ("Abcdefgh1x", CRITERIA),            # no special character
        ("", CRITERIA),
        ("Ab1!", "Password must be 10 characters long"),
        ("Abcdefgh1!x", "Password must be 10 characters long"),
        ("Ab 1!", "Space not allowed in passwords"),  # space wins over length
        ("ab cdefghi", "Space not allowed in passwords"),  # space wins over criteria
        ("abc", CRITERIA),                   # criteria win over length
    ],
)
def test_rejected_passwords(password, message):
    with pytest.raises(ValidationError) as excinfo:
        pass_val(CRITERIA)(None, SimpleNamespace(data=password))
    assert str(excinfo.value) == message


@pytest.mark.parametrize("password", ["Abcdefg1!x", "ZZZZZZZZ9#", "a١B$cdefgh"])
def test_accepted_passwords(password):
    assert pass_val(CRITERIA)(None, SimpleNamespace(data=password)) is None


def test_none_is_checked_as_the_string_none():
    with pytest.raises(ValidationError) as excinfo:
        pass_val(CRITERIA)(None, SimpleNamespace(data=None))
    assert str(excinfo.value) == CRITERIA
