"""Print the CHANGELOG.md section of one version, for the release notes (#19).

Usage: python scripts/changelog_section.py 2.0.0 [CHANGELOG.md]
Exits with status 1 if the version has no section or the section is empty,
so a tag without changelog notes cannot be released.
"""

import re
import sys


def section(text, version):
    heading = re.compile(r"^## \[(?P<version>[^\]]+)\]", re.MULTILINE)
    matches = list(heading.finditer(text))
    for index, match in enumerate(matches):
        if match.group("version") == version:
            end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
            body = text[match.end() : end]
            # Drop the date on the heading line and the link references at the end.
            body = body.split("\n", 1)[1] if "\n" in body else ""
            body = re.sub(r"^\[[^\]]+\]: \S+\s*$", "", body, flags=re.MULTILINE)
            return body.strip()
    return ""


def main(argv):
    if len(argv) not in (2, 3):
        print(__doc__, file=sys.stderr)
        return 2
    path = argv[2] if len(argv) == 3 else "CHANGELOG.md"
    with open(path, encoding="utf-8") as handle:
        notes = section(handle.read(), argv[1])
    if not notes:
        print("no CHANGELOG.md section for %s" % argv[1], file=sys.stderr)
        return 1
    print(notes)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
