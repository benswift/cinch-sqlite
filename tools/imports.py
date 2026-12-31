#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""List the unused imports of each module, because they aren't reported by the compiler.

Types are left out. A type can be required in scope even if its name isn't written, to read or
change the fields of a record.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
SOURCES = [ROOT / "src", ROOT / "checker", ROOT / "tests", ROOT / "examples"]
# After formatting, a long list of names has lines of its own, and an operator is in brackets.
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
        f"{path.relative_to(ROOT)}: {name} isn't used"
        for folder in SOURCES
        for path in sorted(folder.rglob("*.cinch"))
        if path.parent.name != "refuse"
        for name in unused(path.read_text())
    ]
    print(*complaints, sep="\n", end="\n" if complaints else "")
    return 1 if complaints else 0


if __name__ == "__main__":
    sys.exit(main())
