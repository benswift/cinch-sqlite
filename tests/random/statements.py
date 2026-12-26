#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Print random statements for the tables of tests/support/claims.cinch, one on each line.

    statements.py SEED COUNT

They have what the checker has to be careful with: outer joins, aggregates, subqueries,
views, compound statements, and names that are also keywords. SQLite reports a mistake in
about a third of them.
"""

import random
import re
import sys
from dataclasses import dataclass

TABLES = {
    "person": ["id", "name", "age", "height", "photo", "extra", "initial", "size"],
    "pet": ["id", "owner", "name", "weight"],
    "other": ["id", "name"],
    "keyed": ["code", "n"],
    "loose": ["id", "name", "n"],
    "words": ["body"],
    # Views
    "named": ["id", "name"],
    "both": ["id", "name"],
    "indirect": ["id", "name"],
    "padded": ["pet", "owner"],
    "merged": ["id"],
}
NUMBERED = {"person", "pet", "other", "loose", "words"}
COMPUTED = {"initial", "size"}
# SQLite takes these as names where a keyword can't be
KEYWORDS = [
    "over",
    "filter",
    "window",
    "replace",
    "left",
    "full",
    "natural",
    "by",
    "rows",
    "with",
    "desc",
    "end",
]
JOINS = [
    *["JOIN", "INNER JOIN", "LEFT JOIN", "LEFT JOIN", "LEFT OUTER JOIN", "left join"],
    *["RIGHT JOIN", "FULL JOIN", "FULL OUTER JOIN", "CROSS JOIN", ","],
]

R = random.Random()


@dataclass
class Source:
    """Something that a FROM names, or the columns that a join shares, which has no name."""

    name: str
    columns: list[str]
    numbered: bool = False


def one(*some: str) -> str:
    return R.choice(some)


def chance(p: float) -> bool:
    return R.random() < p


def some_name() -> str:
    return (
        R.choice(KEYWORDS) if chance(0.1) else f"{one('a', 'b', 'x')}{R.randint(1, 99)}"
    )


def quoted(name: str) -> str:
    return one(*[name] * 8, f'"{name}"', f"[{name}]", f"`{name}`", name.upper())


def table(name: str) -> Source:
    return Source(name, TABLES[name], name in NUMBERED)


def column(scope: list[Source]) -> str:
    source = R.choice(scope)
    name = "rowid" if source.numbered and chance(0.05) else R.choice(source.columns)
    return (
        f"{source.name}.{quoted(name)}" if source.name and chance(0.9) else quoted(name)
    )


def literal() -> str:
    return one("1", "0", "5", "2.5", "'x'", "'5'", "NULL", "x'01'", "-1", "''")


OPERATORS = [
    *["+", "-", "||", "=", "<", "/", "->>", "AND", "OR", "IS", "IS NOT"],
    *["IS DISTINCT FROM"] * 3,
]


def expression(scope: list[Source], depth: int, aggregates: bool = False) -> str:
    if depth <= 0 or chance(0.45):
        return column(scope) if scope and chance(0.8) else literal()
    if aggregates and chance(0.3):
        return aggregate(scope, depth)

    def inner() -> str:
        return expression(scope, depth - 1, aggregates)

    def subquery(width: int | None = 1) -> str:
        return f"({select(depth - 1, width, scope if chance(0.5) else [])})"

    forms = {
        lambda: f"{one('lower', 'abs', 'length', 'typeof', 'hex')}({inner()})": 6,
        lambda: f"{one('coalesce', 'nullif', 'max', 'min')}({inner()}, {inner()})": 6,
        lambda: f"{inner()} {one(*OPERATORS)} {inner()}": 6,
        lambda: f"({inner()})": 4,
        lambda: f"{one('+', '-', 'NOT ', '~')}{inner()}": 3,
        lambda: (
            f"CASE WHEN {inner()} THEN {inner()}{one('', ' ELSE ' + inner())} END"
        ): 3,
        lambda: f"CAST({inner()} AS {one('INTEGER', 'TEXT', 'REAL', 'BLOB')})": 2,
        lambda: f"{inner()} COLLATE NOCASE": 2,
        lambda: f"{inner()} {one('IS NULL', 'ISNULL', 'NOTNULL', 'IS NOT NULL')}": 2,
        lambda: f"{inner()} {one('IN', 'NOT IN')} {subquery()}": 3,
        lambda: f"{one('', 'NOT ')}EXISTS {subquery(None)}": 4,
        subquery: 8,
    }
    return R.choices(list(forms), list(forms.values()))[0]()


def aggregate(scope: list[Source], depth: int) -> str:
    inner = expression(scope, depth - 1)
    call = one("count(*)", "COUNT(*)", '"count"(*)', f"count(DISTINCT {inner})")
    if chance(0.6):
        call = f"{one('count', 'max', 'min', 'sum', 'total', 'group_concat')}({inner})"
    if chance(0.15):
        call += f" FILTER (WHERE {expression(scope, depth - 1)})"
    if chance(0.2):
        by = f"{one('ORDER', 'PARTITION')} BY {column(scope)}" if scope else ""
        call += f" OVER {one('()', f'({by})', 'w')}"
    return call


def source(depth: int, withs: list[Source]) -> tuple[str, list[Source]]:
    kind = R.random()
    if depth > 0 and kind < 0.15:
        names = R.sample(["id", "name", "n", "age"], R.randint(1, 3))
        made = Source(some_name() if chance(0.85) else one("person", "pet"), names)
        body = select(depth - 1, len(names), names=names, withs=withs)
        return f"({body}){one(' AS ', ' ')}{made.name}", [made]
    if depth > 0 and kind < 0.23:
        inner, sources = joined(depth - 1, withs)
        return f"({inner})", sources
    if withs and kind < 0.4:
        found = R.choice(withs)
    else:
        found = table(one(*TABLES, *["person", "pet"] * 3, "other"))
    if chance(0.35):
        alias = some_name()
        text = f"{found.name}{one(' AS ', ' ')}{alias}"
        return text, [Source(alias, found.columns, found.numbered)]
    return ("main." if found.name in TABLES and chance(0.1) else "") + found.name, [
        found
    ]


def named(sources: list[Source]) -> set[str]:
    return {each.name for each in sources if each.name}


def joined(depth: int, withs: list[Source]) -> tuple[str, list[Source]]:
    text, sources = source(depth, withs)
    for _ in range(R.choice([0, 0, 1, 1, 2])):
        more, others = source(depth, withs)
        both = sources + others
        if named(sources) & named(others):
            continue
        shared = sorted(
            {name for each in sources for name in each.columns}
            & {name for each in others for name in each.columns}
        )
        how = one(*JOINS)
        if how == ",":
            text += f", {more}"
        elif shared and chance(0.35):
            both = [*both, Source("", [R.choice(shared)])]
            text += f" {how} {more} USING ({both[-1].columns[0]})"
        elif shared and how != "CROSS JOIN" and chance(0.2):
            both = [*both, Source("", shared)]
            text += f" NATURAL {how} {more}"
        else:
            same = f"{column(both)} = {column(both)}"
            text += f" {how} {more} ON {one(same, '1', '0', expression(both, 1))}"
        sources = both
    return text, sources


def select(
    depth: int,
    width: int | None,
    outer: list[Source] | None = None,
    names: list[str] | None = None,
    withs: list[Source] | None = None,
) -> str:
    """A query with so many columns, or any number. It can use the columns of an outer one."""
    if width and chance(0.04):
        row = f"({', '.join(literal() for _ in range(width))})"
        return f"VALUES {one(row, f'{row}, ({", ".join(["NULL"] * width)})')}"
    first = core(depth, width, outer or [], names, withs or [])
    if width and depth > 0 and chance(0.12):
        how = one("UNION", "UNION ALL", "INTERSECT", "EXCEPT")
        return (
            f"{first} {how} {core(depth - 1, width, outer or [], names, withs or [])}"
        )
    return first


def core(
    depth: int,
    width: int | None,
    outer: list[Source],
    names: list[str] | None,
    withs: list[Source],
) -> str:
    text, sources = ("", []) if chance(0.03) else joined(depth, withs)
    scope = sources + (outer if chance(0.6) else [])
    aggregates = chance(0.3)
    items = []
    for at in range(width or R.randint(1, 4)):
        if not width and sources and chance(0.25):
            items.append(one("*", *[f"{name}.*" for name in sorted(named(sources))]))
            continue
        simple = scope and chance(0.55)
        item = column(scope) if simple else expression(scope, depth, aggregates)
        name = names[at] if names else one(some_name(), f'"c {at}"', *KEYWORDS[:2])
        items.append(
            item + (f"{one(' AS ', ' ')}{name}" if names or chance(0.5) else "")
        )
    sql = f"SELECT {one('', '', '', 'DISTINCT ', 'ALL ')}{', '.join(items)}"
    if text:
        sql += f" FROM {text}"
        if chance(0.4):
            sql += f" WHERE {expression(scope, 2)}"
    if scope and chance(0.35 if aggregates else 0.06):
        sql += f" GROUP BY {column(scope)}"
        if chance(0.3):
            sql += f" HAVING {expression(scope, 1, True)}"
    if " OVER w" in sql:
        sql += f" WINDOW w AS ({one('', 'ORDER BY 1')})"
    return sql


def query(depth: int) -> str:
    withs: list[Source] = []
    parts = []
    for _ in range(R.choice([0, 0, 0, 0, 1, 2])):
        columns = R.sample(["id", "name", "n"], R.randint(1, 2))
        made = Source(some_name() if chance(0.8) else one("person", "pet"), columns)
        body = select(depth - 1, len(columns), names=columns, withs=withs)
        if re.search(rf"\b{made.name}\b", body, re.IGNORECASE):
            # This can make the table recursive, and its rows endless.
            body += " LIMIT 20"
        listed = one("", f" ({', '.join(columns)})")
        parts.append(f"{made.name}{listed} AS {one('', 'MATERIALIZED ')}({body})")
        withs.append(made)
    start = f"WITH {one('', 'RECURSIVE ')}{', '.join(parts)} " if parts else ""
    order = one(
        "", "", "", " ORDER BY 1", " ORDER BY 1 DESC LIMIT 3", " LIMIT 1 OFFSET 1"
    )
    return (
        start + select(depth, R.choice([None, None, None, 1, 2]), withs=withs) + order
    )


def change() -> str:
    target = table(one("person", "pet", "other", "keyed", "loose", "named"))
    columns = [name for name in target.columns if name not in COMPUTED]
    start = f"WITH {some_name()} AS ({select(1, 1)}) " if chance(0.1) else ""
    returned = [
        one("*", column([target]), column([target]), expression([target], 2))
        for _ in range(3)
    ]
    returning = f" RETURNING {', '.join(returned)}"
    kind = one("INSERT", "INSERT", "UPDATE", "DELETE")
    if kind == "INSERT":
        kind = one("INSERT", "INSERT OR IGNORE", "INSERT OR REPLACE", "REPLACE")
        some = R.sample(columns, R.randint(1, len(columns)))
        row = f"({', '.join(expression([], 1) for _ in some)})"
        rows = one(
            f"VALUES {row}",
            f"VALUES {row} ON CONFLICT DO NOTHING",
            select(1, len(some)),
        )
        return f"{start}{kind} INTO {target.name} ({', '.join(some)}) {rows}{returning}"
    where = one("", f" WHERE {expression([target], 1)}")
    if kind == "DELETE":
        return f"{start}DELETE FROM {target.name}{where}{returning}"
    more, others = joined(1, []) if chance(0.4) else ("", [])
    if target.name in named(others):
        more, others = "", []
    some = R.sample(columns, R.randint(1, min(3, len(columns))))
    stored = ", ".join(f"{name} = {expression([target, *others], 1)}" for name in some)
    how = one("", "OR IGNORE ", "OR REPLACE ")
    using = f" FROM {more}" if more else ""
    return f"{start}UPDATE {how}{target.name} SET {stored}{using}{where}{returning}"


if __name__ == "__main__":
    R.seed(int(sys.argv[1]))
    for _ in range(int(sys.argv[2])):
        print(change() if chance(0.25) else query(R.randint(1, 3)))
