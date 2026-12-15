"""Print the rendered HTML of every field of every form (issue #15).

Used to prove a dependency upgrade does not change the UI: run it before and
after, then diff. usage: python scripts/render_form_fields.py > fields.txt
"""

import inspect
import re
import sys

sys.path.insert(0, ".")  # the imports below need the repository root on sys.path
from hms import create_app  # noqa: E402

app = create_app("testing", environ={"HMS_ENV": "testing", "SECRET_KEY": "x" * 32}, SQLALCHEMY_DATABASE_URI="sqlite://")
from flask_wtf import FlaskForm  # noqa: E402

from hms import forms  # noqa: E402

with app.test_request_context():
    for name, cls in sorted(vars(forms).items()):
        if (
            inspect.isclass(cls)
            and issubclass(cls, FlaskForm)
            and cls is not FlaskForm
            and cls.__module__ == forms.__name__
        ):
            try:
                form = cls()
            except Exception as exc:
                print(name, "cannot instantiate:", type(exc).__name__)
                continue
            for field in form:
                if field.type == "CSRFTokenField":
                    continue
                html = re.sub(r'value="[^"]*"', 'value=""', str(field()))
                print(name, field.name, html)
