#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Write checker/grammar.cinch, SQLite's own grammar for the parser in checker/parse.cinch.

    grammar.py [--check]

Lemon makes tables from SQLite's parse.y, and the source of a release has them, along with the
text of each rule. So the tool reads a statement in the way that SQLite does. With --check,
only say whether the module is that of the SQLite that mise has.
"""

import re
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).parent.parent
MODULE = ROOT / "checker" / "grammar.cinch"
# How the actions of the parser are numbered
LIMITS = {
    "last-state": "YY_MAX_SHIFT",
    "first-shift-reduce": "YY_MIN_SHIFTREDUCE",
    "last-shift-reduce": "YY_MAX_SHIFTREDUCE",
    "accepting": "YY_ACCEPT_ACTION",
    "first-reduce": "YY_MIN_REDUCE",
}
TABLES = {
    "actions": "yy_action",
    "lookaheads": "yy_lookahead",
    "shifts": "yy_shift_ofst",
    "defaults": "yy_default",
    "fallbacks": "yyFallback",
}


def body(source: str, table: str) -> str:
    """What's between the braces of a table, without the comments."""
    found = re.search(rf"\b{table}\[\d*\]\s*=\s*\{{(.*?)\}};", source, re.DOTALL)
    if not found:
        sys.exit(f"SQLite's source has no table {table}")
    return re.sub(r"/\*.*?\*/", "", found[1], flags=re.DOTALL)


def numbers(source: str, table: str) -> list[int]:
    return [int(number) for number in re.findall(r"-?\d+", body(source, table))]


def limit(source: str, name: str) -> int:
    found = re.search(rf"^#define {name}\s+(\d+)$", source, re.MULTILINE)
    if not found:
        sys.exit(f"SQLite's source has no {name}")
    return int(found[1])


def keywords(source: str) -> list[tuple[str, str]]:
    """Each keyword with the grammar's name for it."""
    text = "".join(re.findall(r"'(.)'", body(source, "zKWText")))
    places = zip(numbers(source, "aKWOffset"), numbers(source, "aKWLen"), strict=True)
    words = [text[start : start + size] for start, size in list(places)[1:]]
    names = re.findall(r"TK_(\w+)", body(source, "aKWCode"))
    return sorted(zip(words, names, strict=True))


def constant(name: str, kind: str, value: str, comment: str) -> str:
    return f"\n-- | {comment}\n{name}: {kind}\n{name} = {value}\n"


def text(lines: list[str]) -> str:
    return "\n".join(['"""', *(f"  {line}" for line in lines), '  """'])


def wrapped(items: list[int] | list[str]) -> str:
    return text(textwrap.wrap(" ".join(str(item) for item in items), 96))


def module(source: str) -> str:
    version = re.search(r'^#define SQLITE_VERSION\s+"([\d.]+)"', source, re.MULTILINE)
    symbols = re.findall(r'"([^"]+)"', body(source, "yyTokenName"))
    rules = re.findall(r'"([^"]+)"', body(source, "yyRuleName"))
    made = numbers(source, "yyRuleInfoLhs")
    sizes = [-size for size in numbers(source, "yyRuleInfoNRhs")]
    gotos = numbers(source, "yy_reduce_ofst")
    least = -min(gotos)
    if not version or not len(rules) == len(made) == len(sizes):
        sys.exit("SQLite's source isn't as this script expects it")
    names = [*TABLES, "gotos", *LIMITS, "least-goto", "symbols", "keywords", "rules"]
    parts = [
        f"""\
-- SQLite's grammar, as Lemon has made it into tables for a parser. checker/parse.cinch says how
-- they work. Don't edit them here: tools/grammar.py takes them from the source of SQLite
-- {version[1]}.

{textwrap.fill(f"export {', '.join(names)}", 96, subsequent_indent="  ")}
""",
        *(
            constant(name, "Nat", str(limit(source, table)), f"Lemon's `{table}`")
            for name, table in LIMITS.items()
        ),
        constant(
            "symbols",
            "String",
            wrapped(symbols),
            "The names of its words and of what it makes from them, by number",
        ),
        constant(
            "keywords",
            "String",
            text([f"{word} {name}" for word, name in keywords(source)]),
            "Each keyword, with its name in the grammar",
        ),
        constant(
            "rules",
            "String",
            text(
                [
                    f"{symbol} {size} {rule}"
                    for symbol, size, rule in zip(made, sizes, rules, strict=True)
                ]
            ),
            "Each rule after the number of what it makes and how many parts that has",
        ),
        *(
            constant(name, "String", wrapped(numbers(source, table)), f"`{table}`")
            for name, table in TABLES.items()
        ),
        constant(
            "least-goto",
            "Nat",
            str(least),
            "What's added to each number in `gotos`, so that none is negative",
        ),
        constant(
            "gotos",
            "String",
            wrapped([goto + least for goto in gotos]),
            "`yy_reduce_ofst`",
        ),
    ]
    return "".join(parts)


def main() -> int:
    where = subprocess.run(
        ["mise", "where", "http:sqlite"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
    made = module((Path(where) / "sqlite3.c").read_text(errors="replace"))
    if "--check" not in sys.argv:
        MODULE.write_text(made)
    elif MODULE.read_text() != made:
        print(
            "checker/grammar.cinch isn't the grammar of this SQLite: run tools/grammar.py"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
