"""Every number in the technical report must have a source (#21).

Measured numbers live in docs/evidence/; planning figures (estimates, weights,
decision and risk scores) are decisions recorded in governance.md and
modernization.md. Like test_evaluation_numbers.py this is a verbatim guard
against typed-in figures, not a proof that each number is in the right file.
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
NUMBER = re.compile(r"(?<![\w.#/-])\d+(?:\.\d+)?(?![\w/])")


def _sources():
    files = [p for p in (ROOT / "docs" / "evidence").rglob("*") if p.is_file()]
    files += [ROOT / "docs" / "governance.md", ROOT / "docs" / "modernization.md"]
    return "".join(
        p.read_text(encoding="utf-8", errors="ignore")
        for p in files
        if p.suffix in {".txt", ".md", ".json", ".log", ".xml"}
    )


def test_every_number_in_the_report_has_a_source():
    report = (ROOT / "docs" / "report" / "report.md").read_text(encoding="utf-8")
    body = report.split("\n---\n", 1)[1]  # skip the YAML metadata block
    numbers = set(NUMBER.findall(body))
    assert numbers, "no numbers found: the pattern or the file changed"
    sources = _sources()
    assert sorted((n for n in numbers if n not in sources), key=float) == []
