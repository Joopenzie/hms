"""Every number in docs/evaluation.md must appear in docs/evidence/ (#20).

A guard against typed-in figures, not a proof: it checks that each number occurs
verbatim somewhere in the evidence files, not that it occurs in the right one.
The "Source" column of evaluation.md names the right file for a reader.
"""

import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
NUMBER = re.compile(r"(?<![\w.#/-])\d+(?:\.\d+)?(?![\w/])")


def test_every_number_in_the_evaluation_is_in_the_evidence():
    evaluation = (ROOT / "docs" / "evaluation.md").read_text(encoding="utf-8")
    evidence = "".join(
        path.read_text(encoding="utf-8", errors="ignore")
        for path in (ROOT / "docs" / "evidence").rglob("*")
        if path.is_file() and path.suffix in {".txt", ".md", ".json", ".log", ".xml"}
    )
    numbers = set(NUMBER.findall(evaluation))
    assert numbers, "no numbers found: the pattern or the file changed"
    assert sorted(n for n in numbers if n not in evidence) == []
