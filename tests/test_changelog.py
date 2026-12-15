"""The release workflow takes its notes from CHANGELOG.md (#19)."""

import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "changelog_section.py"

SAMPLE = """# Changelog

## [Unreleased]

## [1.1.0] - 2026-01-02

### Fixed

- second

## [1.0.0] - 2026-01-01

### Added

- first

[1.1.0]: https://example.invalid/1.1.0
[1.0.0]: https://example.invalid/1.0.0
"""


def run(version, path):
    return subprocess.run(
        [sys.executable, str(SCRIPT), version, str(path)], capture_output=True, text=True, check=False
    )


def test_middle_section(tmp_path):
    path = tmp_path / "CHANGELOG.md"
    path.write_text(SAMPLE, encoding="utf-8")
    result = run("1.1.0", path)
    assert result.returncode == 0
    assert result.stdout.strip() == "### Fixed\n\n- second"


def test_last_section_without_link_references(tmp_path):
    path = tmp_path / "CHANGELOG.md"
    path.write_text(SAMPLE, encoding="utf-8")
    assert run("1.0.0", path).stdout.strip() == "### Added\n\n- first"


def test_unknown_or_empty_version_fails(tmp_path):
    path = tmp_path / "CHANGELOG.md"
    path.write_text(SAMPLE, encoding="utf-8")
    assert run("9.9.9", path).returncode == 1
    assert run("Unreleased", path).returncode == 1


def test_repository_changelog_has_notes_for_2_0_1():
    result = run("2.0.1", ROOT / "CHANGELOG.md")
    assert result.returncode == 0
    assert "#44" in result.stdout


def test_repository_changelog_has_notes_for_the_current_release():
    result = run("2.0.0", ROOT / "CHANGELOG.md")
    assert result.returncode == 0
    assert "### Upgrade notes" in result.stdout
    assert "[2.0.0]:" not in result.stdout
