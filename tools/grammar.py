#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Write checker/grammar.cinch, SQLite's own grammar for the parser in checker/parse.cinch.

    grammar.py [--check]

The source of a release contains the tables that Lemon has generated from SQLite's parse.y, and the
text of each rule. So a statement is parsed by the checker in the same way as in SQLite. With
--check, nothing is written, and it's an error if the module is out of date.
"""

import re
import subprocess
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).parent.parent
MODULE = ROOT / "checker" / "grammar.cinch"
# The numbers of the parser's actions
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
    """The content between the braces of a table, without the comments."""
    found = re.search(rf"\b{table}\[\d*\]\s*=\s*\{{(.*?)\}};", source, re.DOTALL)
    if not found:
        sys.exit(f"there's no table {table} in SQLite's source")
    return re.sub(r"/\*.*?\*/", "", found[1], flags=re.DOTALL)


def numbers(source: str, table: str) -> list[int]:
    return [int(number) for number in re.findall(r"-?\d+", body(source, table))]


def limit(source: str, name: str) -> int:
    found = re.search(rf"^#define {name}\s+(\d+)$", source, re.MULTILINE)
    if not found:
        sys.exit(f"there's no {name} in SQLite's source")
    return int(found[1])


def keywords(source: str) -> list[tuple[str, str]]:
    """Each keyword with its name in the grammar."""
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
        sys.exit("the tables in SQLite's source don't match this script")
    names = [*TABLES, "gotos", *LIMITS, "least-goto", "symbols", "keywords", "rules"]
    parts = [
        f"""\
-- SQLite's grammar, as tables for a parser that are generated with Lemon. How they work is explained
-- in checker/parse.cinch. Don't edit this file: it's written with tools/grammar.py from the source of
-- SQLite {version[1]}.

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
            "The names of the terminal and nonterminal symbols, by number",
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
            "Each rule, after the number of its left-hand symbol and the number of its parts",
        ),
        *(
            constant(name, "String", wrapped(numbers(source, table)), f"`{table}`")
            for name, table in TABLES.items()
        ),
        constant(
            "least-goto",
            "Nat",
            str(least),
            "The number that's added to each one in `gotos`, so that none is negative",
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
            "checker/grammar.cinch is out of date: run tools/grammar.py"
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
