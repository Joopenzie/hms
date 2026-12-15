"""Application factory and blueprints (issue #9, findings F1, F15, F16)."""

import importlib
import pkgutil
import subprocess
import sys
from pathlib import Path

import hms
from hms import create_app

REPO_DIR = Path(__file__).resolve().parents[1]

# The 18 URL rules of the legacy Routes.py (plus /static), as they were at
# v0-legacy-baseline. Blueprints must not change a single URL or method; the
# only deliberate change is #34: two routes that change data became POST-only.
LEGACY_RULES = {
    ("/", ("GET", "POST")),
    ("/login", ("GET", "POST")),
    ("/index", ("GET",)),
    ("/CreatePatient", ("GET", "POST")),
    ("/DeletePatient", ("GET", "POST")),
    ("/deletepatient2", ("GET", "POST")),
    ("/SearchPatient", ("GET", "POST")),
    ("/UpdatePatient", ("GET", "POST")),
    ("/UpdatePatient2", ("GET", "POST")),
    ("/ViewAllPatients", ("GET",)),
    ("/GetPatientDetails/Medicine", ("GET", "POST")),
    ("/IssueMedicine", ("GET", "POST")),
    ("/medicine_update", ("POST",)),  # was GET+POST until #34
    ("/GetPatientDetails/Diagnostics", ("GET", "POST")),
    ("/Diagnostics", ("GET", "POST")),
    ("/updatetest", ("POST",)),  # was GET+POST until #34
    ("/FinalBilling", ("GET", "POST")),
    ("/Discharge", ("POST",)),
    ("/logout", ("GET",)),
    ("/healthz", ("GET",)),  # new in #17: container healthcheck, no login
}


def test_urls_are_unchanged(app):
    rules = {
        (rule.rule, tuple(sorted(rule.methods - {"HEAD", "OPTIONS"})))
        for rule in app.url_map.iter_rules()
        if rule.endpoint != "static"
    }
    assert rules == LEGACY_RULES


def test_each_business_area_is_its_own_blueprint(app):
    assert set(app.blueprints) == {"auth", "patients", "pharmacy", "diagnostics", "billing", "ops"}


def test_app_is_created_without_touching_a_database(tmp_path):
    missing = tmp_path / "does-not-exist.db"
    app = create_app(
        "testing",
        environ={"HMS_ENV": "testing", "SECRET_KEY": "k" * 64},
        SQLALCHEMY_DATABASE_URI="sqlite:///" + missing.as_posix(),
    )
    assert app.url_map is not None
    assert not missing.exists()


def test_every_module_imports_without_a_database(tmp_path):
    """Fresh interpreter, empty working directory, no HMS.db anywhere near."""
    code = (
        "import importlib, pkgutil, hms\n"
        "names = [m.name for m in pkgutil.walk_packages(hms.__path__, 'hms.')]\n"
        "[importlib.import_module(n) for n in names]\n"
        "print(len(names))\n"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(tmp_path),
        capture_output=True,
        text=True,
        env={"PYTHONPATH": str(REPO_DIR), "SYSTEMROOT": "C:\\Windows", "PATH": ""},
    )
    assert result.returncode == 0, result.stderr
    assert int(result.stdout.strip()) >= 15
    assert list(tmp_path.iterdir()) == []


def test_importing_the_package_creates_no_global_app():
    for info in pkgutil.walk_packages(hms.__path__, "hms."):
        module = importlib.import_module(info.name)
        assert not any(type(value).__name__ == "Flask" for value in vars(module).values()), info.name
