#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Name the SQL and Cinch code in the documents that isn't in an example, which the tests run."""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
DOCUMENTS = ["README.md", "docs/examples.md", "docs/migrations.md"]


def main() -> int:
    examples = [
        path.read_text()
        for path in (ROOT / "examples").rglob("*.*")
        if path.suffix in {".sql", ".cinch"}
    ]
    failed = False
    for document in DOCUMENTS:
        blocks = re.findall(
            r"^```(?:sql|cinch)\n(.*?)^```",
            (ROOT / document).read_text(),
            re.DOTALL | re.MULTILINE,
        )
        strange = [
            block
            for block in blocks
            if not any(block in example for example in examples)
        ]
        for block in strange:
            print(f"{document}: this isn't in an example:\n{block}")
        failed = failed or bool(strange) or not blocks
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
