#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Name the SQL and Cinch code in the README that isn't in an example, which the tests run."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def main() -> int:
    examples = [
        path.read_text()
        for path in (ROOT / "examples").rglob("*.*")
        if path.suffix in {".sql", ".cinch"}
    ]
    blocks = re.findall(
        r"^```(?:sql|cinch)\n(.*?)^```",
        (ROOT / "README.md").read_text(),
        re.DOTALL | re.MULTILINE,
    )
    strange = [
        block for block in blocks if not any(block in example for example in examples)
    ]
    for block in strange:
        print(f"README.md: this isn't in an example:\n{block}")
    return 1 if strange or not blocks else 0


if __name__ == "__main__":
    sys.exit(main())
