"""Test data and helpers shared by the characterisation tests."""
import datetime
import re

from werkzeug.security import generate_password_hash

# Passwords satisfy the legacy login validator (pass_val): exactly 10 characters,
# at least one digit, one special character and one upper-case letter.
USERS = {
    "desk": ("desk0001@A", "Desk@1234A"),
    "desk2": ("desk0002@A", "Desk@5678A"),
    "pharmacy": ("pharm001@P", "Phar@1234P"),
    "pharmacy2": ("pharm002@P", "Phar@5678P"),
    "diagnostics": ("diag0001@D", "Diag@1234D"),
}
# Explicit role of each test user (issue #12); the login suffix no longer decides it.
ROLE = {
    "desk": "registration_desk_executive",
    "desk2": "registration_desk_executive",
    "pharmacy": "pharmacy_executive",
    "pharmacy2": "pharmacy_executive",
    "diagnostics": "diagnostic_executive",
}

TODAY = datetime.date.today()
MEDICINES = [  # id, name, unit price, stock
    (1, "Paracetamol", 10, 100),
    (2, "Amoxicillin", 25, 50),
]
DIAGNOSES = [  # id, name, price
    (1, "blood test", 200),
    (2, "MRI", 3000),
]
PATIENTS = [  # id, name, age, ssn, admitted (days ago), bed, address, city, state, status
    (1, "Alice", 40, "100000001", 3, "General ward", "Main street 1", "Chennai", "Tamil Nadu", "Admitted"),
    (2, "Bob", 55, "100000002", 10, "single room", "Park road 2", "Pune", "Maharashtra", "Admitted"),
    (3, "Carol", 30, "100000003", 5, "Semi sharing", "Lake view 3", "Delhi", "Delhi", "Discharged"),
]


def hashed(password):
    """What the application stores for ``password`` (issue #11)."""
    return generate_password_hash(password)


def login(client, role):
    username, password = USERS[role]
    return client.post(
        "/login", data={"username": username, "password": password}, follow_redirects=True
    )


def flashes(response):
    """Flash messages rendered by layout.html as <div class="alert alert-...">."""
    return re.findall(r'<div class="alert alert-(\w+)">(.*?)</div>', response.get_data(as_text=True))


def location(response):
    """Redirect target path. Werkzeug 1.x returns an absolute URL, 2.1+ a relative one."""
    from urllib.parse import urlparse

    return urlparse(response.headers["Location"]).path
