#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Name the imports that a module doesn't use, because the compiler says nothing of them.

It passes over types. A module can need one in scope without writing its name, to read or
change the fields of a record.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SOURCES = [ROOT / "src", ROOT / "checker", ROOT / "tests", ROOT / "examples"]
# The formatter gives a long list of names lines of its own, and an operator has brackets.
IMPORT = re.compile(
    r"^import +(?P<module>[^\s(]+)(?: +as +(?P<alias>\S+))?"
    r"(?: *\((?P<names>(?:\([^()]*\)|[^()])*)\))?",
    re.MULTILINE,
)
LITERALS_AND_COMMENTS = re.compile(
    r"""'(?:\\u\{\w+\}|\\.|[^'\\])'|\"{3}.*?\"{3}|"(?:\\.|[^"\\])*"|--[^\n]*""",
    re.DOTALL,
)


def unused(source: str) -> list[str]:
    text = LITERALS_AND_COMMENTS.sub("", source)
    words = set(re.findall(r"[\w!?'-]+/?", IMPORT.sub("", text)))
    found = []
    for made in IMPORT.finditer(text):
        if made["names"]:
            names = [name.strip() for name in made["names"].split(",")]
            found += [
                name
                for name in names
                if name[0].islower() and not {name, f"{name}/"} & words
            ]
        elif made["alias"] and f"{made['alias']}/" not in words:
            found.append(made["module"])
    return found


def main() -> int:
    complaints = [
        f"{path.relative_to(ROOT)}: nothing uses {name}"
        for folder in SOURCES
        for path in sorted(folder.rglob("*.cinch"))
        if path.parent.name != "refuse"
        for name in unused(path.read_text())
    ]
    print(*complaints, sep="\n", end="\n" if complaints else "")
    return 1 if complaints else 0


if __name__ == "__main__":
    sys.exit(main())
