#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Print random statements for the tables of tests/support/claims.cinch, one on each line.

    statements.py SEED COUNT

They contain what's difficult for the checker: conditions that limit the values of a column, or
that match one row at most, outer joins, aggregates, windows, subqueries, recursion, views,
compound statements, parameters, and names that are also keywords. About a third of them are
errors in SQLite.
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
    # All combinations of a few values and NULL
    "gaps": ["a", "b", "c", "d", "e"],
    "words": ["body"],
    # Several kinds of unique columns. In the next two tables, some new rows are ignored
    "label": ["id", "name", "code", "kind", "owner", "place", "alias"],
    "picky": ["id", "name"],
    "guarded": ["id", "name"],
    # The values of these are limited by CHECK constraints
    "task": ["id", "state", "done", "effort", "owner"],
    "setting": ["id", "theme", "level"],
    "only": ["kind", "n", "note", "m"],
    # Views
    "named": ["id", "name"],
    "both": ["id", "name"],
    "indirect": ["id", "name"],
    "padded": ["pet", "owner"],
    "merged": ["id"],
    "totals": ["n", "oldest", "load"],
    "owners": ["owner", "pets", "first", "load"],
    "labels": ["code", "title", "owner"],
    "parts": ["id", "part", "place"],
}
NUMBERED = {
    *["person", "pet", "other", "loose", "gaps", "words", "label", "picky", "guarded"],
    *["task", "setting", "only"],
}
# The columns by which a row can be identified, or almost
KEYS = {
    "person": [["id"], ["rowid"]],
    "pet": [["id"], ["rowid"]],
    "other": [["id", "name"], ["rowid"]],
    "keyed": [["code"]],
    "loose": [["id"]],
    "gaps": [["rowid"]],
    "label": [
        *[["id"], ["name"], ["code"], ["kind"], ["alias"], ["place"]],
        *[["owner", "place"]] * 3,
    ],
    "picky": [["id"], ["name"]],
    "guarded": [["id"]],
    "task": [["id"], ["state", "owner"], ["state"]],
    "setting": [["id"], ["theme"]],
    "only": [["n"], ["m"], ["n", "kind"], ["note", "m"]],
    "named": [["id"]],
    "owners": [["owner"]],
    "labels": [["code"], ["title"]],
    "totals": [["n"]],
    "both": [["id"]],
}
COMPUTED = {"initial", "size", "e"}
# These are valid as names in SQLite, except where a keyword is possible
KEYWORDS = [
    *["over", "filter", "window", "replace", "left", "full", "natural", "by", "rows"],
    *["with", "desc", "end"],
]
JOINS = [
    *["JOIN", "INNER JOIN", "LEFT JOIN", "LEFT JOIN", "LEFT OUTER JOIN", "left join"],
    *["RIGHT JOIN", "FULL JOIN", "FULL OUTER JOIN", "CROSS JOIN", ","],
]
NUMBERS = [
    *[
        "0",
        "1",
        "1",
        "2",
        "5",
        "5",
        "-1",
        "-7",
        "10",
        "64",
        "0x10",
        "0.0",
        "2.5",
        "-0.5",
    ],
    *["1e300", "9e999", "9223372036854775807", "-9223372036854775808"],
    *["9223372036854775808", "4611686018427387904"],
]
# Values that are in many rows, for columns with these names
FAMILIAR = {
    **dict.fromkeys(
        ["id", "age", "n", "owner", "pets", "a", "b", "d"], ["0", "1", "5"]
    ),
    **dict.fromkeys(["name", "code", "c", "initial"], ["'5'", "'x'", "''", "'Rex'"]),
    **dict.fromkeys(["title", "alias"], ["'5'", "'x'", "'X'", "'a'", "'REX'"]),
    **dict.fromkeys(["kind", "place"], ["'5'", "5", "0", "1", "'1'"]),
    **dict.fromkeys(["state", "theme", "note"], ["'x'", "'5'", "'open'", "'light'"]),
    **dict.fromkeys(["done", "effort", "level", "m"], ["0", "1", "5", "TRUE"]),
}
WORDS = ["'x'", "'5'", "''", "'-7'", "'1e5'", "'Rex'", "'0'"]
OTHERS = ["NULL", "NULL", "NULL", "x'01'", "x''", "x'35'", "TRUE", "FALSE"]
JSON = [
    """'{"a": 1, "b": [null, 2.5, "x"]}'""",
    """'[1, null, 2.5, "x", {"a": true}]'""",
    "'null'",
    "'5'",
]
PATHS = ["'$'", "'$.a'", "'$.b[1]'", "'$[0]'", "'$[1]'", "'$.c'", "'a'"]
JSON_COLUMNS = ["key", "value", "type", "atom", "id", "parent", "fullkey", "path"]
# Table-valued functions from the program, each with its number of arguments and its columns
LISTINGS = {
    "parted": (1, ["part", "place"]),
    "spread": (2, ["n", "odd", "extra", "name", "half"]),
    "listed": (1, ["name"]),
    "noises": (0, ["name"]),
}
COMPARISONS = ["=", "==", "<>", "!=", "<", "<=", ">", ">="]
OPERATORS = [
    *["+", "-", "*", "/", "%", "||", "&", "|", "<<", ">>", "AND", "OR", *COMPARISONS],
    *["IS", "IS NOT", "IS DISTINCT FROM", "IS NOT DISTINCT FROM", "LIKE", "NOT GLOB"],
    "REGEXP",
]
# Functions, each with the possible numbers of its arguments
FUNCTIONS = {
    **dict.fromkeys(["abs", "length", "lower", "upper", "hex", "typeof"], [1]),
    **dict.fromkeys(["octet_length", "quote", "unicode", "sign", "likely"], [1]),
    **dict.fromkeys(["unlikely", "json_quote", "json_valid"], [1]),
    **dict.fromkeys(["ifnull", "nullif", "instr", "timediff"], [2]),
    **dict.fromkeys(["coalesce", "max", "min", "iif", "if", "substr"], [2, 3]),
    **dict.fromkeys(["trim", "ltrim", "rtrim", "round", "unhex"], [1, 2]),
    **dict.fromkeys(["date", "time", "datetime", "julianday", "unixepoch"], [0, 1, 2]),
    **dict.fromkeys(["strftime", "char"], [1, 2]),
    **dict.fromkeys(["concat", "format", "printf", "json_array"], [1, 2, 3]),
    "concat_ws": [2, 3],
    "replace": [3],
    # Application-defined functions
    **dict.fromkeys(["slugged", "noisy", "halved", "is_odd", "whatever"], [1]),
    "tallied": [0, 1, 2, 3],
    "packed": [2],
}
FRAMES = [
    *["UNBOUNDED PRECEDING", "CURRENT ROW", "1 PRECEDING"],
    *["BETWEEN 1 PRECEDING AND 1 FOLLOWING", "BETWEEN 2 PRECEDING AND 1 PRECEDING"],
    *["BETWEEN 1 FOLLOWING AND 3 FOLLOWING", "BETWEEN CURRENT ROW AND CURRENT ROW"],
    *["BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING"],
]
EXCLUDED = ["CURRENT ROW", "GROUP", "TIES", "NO OTHERS"]
CASTS = ["INTEGER", "TEXT", "REAL", "BLOB", "NUMERIC", "VARCHAR(5)", "DECIMAL"]

R = random.Random()
# The number of parameters in the statement so far, and the probability of another one
PARAMETERS = {"made": 0, "chance": 0.0}


@dataclass
class Source:
    """A source in a FROM clause, or the shared columns of a join, for which the name is empty."""

    name: str
    columns: list[str]
    numbered: bool = False
    keys: list[list[str]] | None = None


def one[T](*some: T) -> T:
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
    if source.numbered and chance(0.05):
        name = one("rowid", "_rowid_", "oid")
    else:
        name = R.choice(source.columns)
    return (
        f"{source.name}.{quoted(name)}" if source.name and chance(0.9) else quoted(name)
    )


def parameter() -> str:
    """A new parameter, or sometimes one that's already in the statement."""
    if not PARAMETERS["made"] or chance(0.8):
        PARAMETERS["made"] += 1
        return f":p{PARAMETERS['made']}"
    return f":p{R.randint(1, PARAMETERS['made'])}"


def literal() -> str:
    if chance(PARAMETERS["chance"]):
        return parameter()
    return one(R.choice(NUMBERS), R.choice(NUMBERS), R.choice(WORDS), R.choice(OTHERS))


def familiar(name: str) -> str:
    """A literal to compare a column with."""
    if chance(PARAMETERS["chance"]):
        return parameter()
    some = FAMILIAR.get(re.sub(r"\W", "", name.split(".")[-1]).lower())
    return R.choice(some) if some and chance(0.7) else literal()


def expression(scope: list[Source], depth: int, aggregates: bool = False) -> str:
    if depth <= 0 or chance(0.4):
        return column(scope) if scope and chance(0.8) else literal()
    if aggregates and chance(0.35):
        return aggregate(scope, depth)

    def inner() -> str:
        return expression(scope, depth - 1, aggregates)

    def subquery(width: int | None = 1) -> str:
        outer = scope if chance(0.5) else []
        start, withs = with_tables(depth - 1, [0] * 9 + [1], outer)
        found = select(depth - 1, width, outer, withs=withs)
        return f"({start}{found}{ending() if chance(0.2) else ''})"

    def when() -> str:
        return f"WHEN {condition(scope, 1) if scope else inner()} THEN {inner()}"

    otherwise = one("", f" ELSE {inner()}")
    forms = {
        lambda: call(inner): 10,
        lambda: f"{inner()} {R.choice(OPERATORS)} {inner()}": 9,
        lambda: f"({inner()})": 3,
        lambda: f"{one('+', '-', '-', 'NOT ', '~')}{inner()}": 4,
        lambda: f"CASE {when()}{one('', ' ' + when())}{otherwise} END": 4,
        lambda: (
            f"CASE {inner()} WHEN {inner()} THEN {inner()} WHEN {literal()} "
            f"THEN {inner()}{otherwise} END"
        ): 2,
        lambda: (
            f"iif({condition(scope, 1) if scope else inner()}, {inner()}, {inner()})"
        ): 2,
        lambda: f"CAST({inner()} AS {R.choice(CASTS)})": 3,
        lambda: f"{inner()} COLLATE NOCASE": 1,
        lambda: f"{inner()} {one('->', '->>')} {R.choice([*PATHS, '0', '1'])}": 1,
        lambda: f"{R.choice(JSON)} {one('->', '->>')} {R.choice([*PATHS, '1'])}": 1,
        lambda: f"json_extract({R.choice(JSON)}, {R.choice(PATHS[:-1])})": 1,
        lambda: f"{inner()} {one('IN', 'NOT IN')} {subquery()}": 2,
        lambda: f"{one('', 'NOT ')}EXISTS {subquery(None)}": 3,
        subquery: 8,
    }
    if scope:
        forms[lambda: condition(scope, depth)] = 6
    return R.choices(list(forms), list(forms.values()))[0]()


def call(inner) -> str:
    if chance(0.02):
        return one("random()", "changes()", "last_insert_rowid()", "sqlite_version()")
    if chance(0.05):
        return f"likelihood({inner()}, 0.5)"
    name = R.choice(list(FUNCTIONS))
    return f"{name}({', '.join(inner() for _ in range(R.choice(FUNCTIONS[name])))})"


def condition(scope: list[Source], depth: int) -> str:
    """A condition that limits the values of its columns if it's true, or if it's false."""
    if depth > 0 and chance(0.45):
        some, more = condition(scope, depth - 1), condition(scope, depth - 1)
        truth = one("TRUE", "NOT TRUE", "FALSE", "NOT FALSE", "1", "NULL", "NOT NULL")
        return one(
            *[f"({some} AND {more})", f"({some} OR {more})", f"NOT ({some})"] * 3,
            *[f"({some}) IS {truth}", f"iif({some}, {more}, {literal()})"],
            f"CASE WHEN {some} THEN {more} END",
            f"likely({some})",
            f"coalesce({some}, {more})",
        )
    here = column(scope)
    there = column(scope) if chance(0.3) else familiar(here)
    how = one(*COMPARISONS, *COMPARISONS, "IS", "IS NOT", "IS DISTINCT FROM")
    listed = ", ".join(
        column(scope) if chance(0.15) else familiar(here)
        for _ in range(R.randint(0, 3))
    )
    no = one("", "", "NOT ")
    return one(
        *[f"{here} {how} {there}", f"{there} {how} {here}"] * 3,
        *[f"{here} IS NOT NULL", f"{here} NOTNULL", f"{here} IS NULL", here],
        f"{here} {no}BETWEEN {familiar(here)} AND {familiar(here)}",
        f"{here} {no}BETWEEN {familiar(here)} AND {there}",
        f"{literal()} {no}BETWEEN {here} AND {there}",
        *[f"{here} {no}IN ({listed})", f"{here} {no}IN ({listed})"],
        f"{here} {no}LIKE {one(there, "'%5%'")}",
        f"{here} {no}REGEXP {there}",
        f"{here} {one('+', '-', '*', '||', '&')} {literal()} {how} {literal()}",
        f"({here}, {column(scope)}) {how} ({there}, {literal()})",
        f"({here}, {there}) {no}IN (SELECT id, name FROM {one('pet', 'other')})",
        f"{here} {no}IN listed({there})",
        f"{one('coalesce', 'ifnull', 'nullif', 'max', 'min')}({here}, 1) {how} {there}",
        f"{one('abs', 'length', 'lower', 'typeof', 'sign')}({here}) {how} {there}",
        f"{one('slugged', 'halved', 'is_odd', 'whatever')}({here}) {how} {there}",
    )


def aggregate(scope: list[Source], depth: int) -> str:
    inner = expression(scope, depth - 1)
    windowed = chance(0.3)
    if windowed and chance(0.5):
        apart = one("", f", {R.choice([0, 1, 2])}", f", 1, {literal()}")
        made = one(
            *[
                "row_number()",
                "rank()",
                "dense_rank()",
                "percent_rank()",
                "cume_dist()",
            ],
            *[f"ntile({R.randint(1, 3)})", f"nth_value({inner}, {R.randint(1, 3)})"],
            *[f"{one('lag', 'lead')}({inner}{apart})"] * 4,
            *[f"{one('first_value', 'last_value')}({inner})"] * 3,
        )
        return f"{made} OVER {window(scope)}"
    order = f" ORDER BY {column(scope)}" if scope and chance(0.1) else ""
    unique = "DISTINCT " if chance(0.1) and not windowed else ""
    name = one(
        *["count", "max", "min", "sum", "total", "avg", "group_concat"],
        "json_group_array",
        # Application-defined ones
        *["middling", "amount", "any_odd"],
    )
    made = one(
        *["count(*)", "COUNT(*)", '"count"(*)', f"string_agg({inner}, ','{order})"],
        *["amount()", f"strung({inner}, {literal()}{order})"],
        *[f"{name}({unique}{inner}{order})"] * 6,
    )
    if chance(0.2):
        said = condition(scope, 1) if scope else expression(scope, depth - 1)
        made += f" FILTER (WHERE {said})"
    return f"{made} OVER {window(scope)}" if windowed else made


def window(scope: list[Source]) -> str:
    if chance(0.25):
        return one("w", "(w)", f"(w ROWS {R.choice(FRAMES)})")
    return f"({window_parts(scope)})"


def window_parts(scope: list[Source]) -> str:
    parts = []
    if scope and chance(0.3):
        parts.append(f"PARTITION BY {column(scope)}")
    ordered = scope and chance(0.6)
    if ordered:
        parts.append(f"ORDER BY {column(scope)}{one('', ' DESC', ' NULLS LAST')}")
    if chance(0.5):
        how = one("ROWS", "RANGE", "GROUPS") if ordered else "ROWS"
        without = f" EXCLUDE {R.choice(EXCLUDED)}" if chance(0.3) else ""
        parts.append(f"{how} {R.choice(FRAMES)}{without}")
    return " ".join(parts)


def listing(scope: list[Source], depth: int) -> tuple[str, list[Source]]:
    """The rows of an application-defined function."""
    name, alias = R.choice(list(LISTINGS)), some_name()
    count, columns = LISTINGS[name]
    given = ", ".join(expression(scope, depth) for _ in range(count))
    return f"{name}({given}) AS {alias}", [Source(alias, columns, True)]


def source(
    depth: int, withs: list[Source], outer: list[Source]
) -> tuple[str, list[Source]]:
    kind = R.random()
    if depth > 0 and kind < 0.15:
        names = R.sample(["id", "name", "n", "age"], R.randint(1, 3))
        made = Source(some_name() if chance(0.85) else one("person", "pet"), names)
        around = outer if chance(0.5) else []
        body = select(depth - 1, len(names), around, names, withs)
        return f"({body}){one(' AS ', ' ')}{made.name}", [made]
    if depth > 0 and kind < 0.23:
        inner, sources = joined(depth - 1, withs, outer)
        if chance(0.7) or len(named(sources)) < 2:
            return f"({inner})", sources
        alias = some_name()
        columns = [name for each in sources for name in each.columns]
        return f"({inner}) AS {alias}", [Source(alias, columns)]
    if kind < 0.27:
        alias = some_name()
        made = one("json_each", "json_tree")
        return f"{made}({R.choice(JSON)}) AS {alias}", [Source(alias, JSON_COLUMNS)]
    if kind < 0.31:
        # There's always one row here
        alias, inside = some_name(), table(one("pet", "person", "gaps"))
        items = f"count(*) AS n, max({column([inside])}) AS id"
        made = f"(SELECT {items} FROM {inside.name}) AS {alias}"
        return made, [Source(alias, ["n", "id"])]
    if kind < 0.33:
        alias = some_name()
        rows = one("(1, 'x')", "(1, NULL), (2.5, 'y')", "(5, 0), (NULL, 1)")
        return f"(VALUES {rows}) AS {alias}", [Source(alias, ["column1", "column2"])]
    if kind < 0.37:
        return listing(outer, min(depth, 1))
    if withs and kind < 0.45:
        found = R.choice(withs)
    else:
        found = table(one(*TABLES, *["person", "pet", "gaps"] * 3, "other"))
    if chance(0.35):
        alias = some_name()
        text = f"{found.name}{one(' AS ', ' ')}{alias}"
        return text, [Source(alias, found.columns, found.numbered)]
    return ("main." if found.name in TABLES and chance(0.1) else "") + found.name, [
        found
    ]


def named(sources: list[Source]) -> set[str]:
    return {each.name for each in sources if each.name}


def joined(
    depth: int, withs: list[Source], outer: list[Source]
) -> tuple[str, list[Source]]:
    text, sources = source(depth, withs, outer)
    for _ in range(R.choice([0, 0, 1, 1, 2])):
        more, others = source(depth, withs, outer)
        if named(sources) and chance(0.04):
            # The arguments of a function can be columns of the tables on the left
            alias = some_name()
            more = (
                f"json_each(json_array({column(sources)}, {column(sources)})) {alias}"
            )
            others = [Source(alias, JSON_COLUMNS)]
        elif named(sources) and chance(0.06):
            more, others = listing(sources, 1)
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
            text += f" {how} {more} ON {one(same, same, '1', '0', condition(both, 1))}"
        sources = both
    return text, sources


def ending() -> str:
    limits = [
        f"LIMIT {literal()}" if chance(PARAMETERS["chance"]) else "LIMIT 2",
        "LIMIT 1",
        "LIMIT 1",
        "LIMIT 0",
        "LIMIT -1",
        "LIMIT 1 OFFSET 1",
        "LIMIT 1 + 1",
    ]
    return one("", " ORDER BY 1") + f" {R.choice(limits)}"


def select(
    depth: int,
    width: int | None,
    outer: list[Source] | None = None,
    names: list[str] | None = None,
    withs: list[Source] | None = None,
) -> str:
    """A query with this many columns, or any number. Columns of an outer one can be used in it."""

    def arm() -> str:
        if width and chance(0.05):
            rows = [
                f"({', '.join(literal() for _ in range(width))})"
                for _ in range(R.randint(1, 3))
            ]
            return f"VALUES {', '.join(rows)}"
        return core(max(depth, 0), width, outer or [], names, withs or [])

    arms = arm()
    while width and depth > 0 and chance(0.12):
        arms += f" {one('UNION', 'UNION ALL', 'INTERSECT', 'EXCEPT')} {arm()}"
    return arms


def core(
    depth: int,
    width: int | None,
    outer: list[Source],
    names: list[str] | None,
    withs: list[Source],
) -> str:
    text, sources = ("", []) if chance(0.08) else joined(depth, withs, outer)
    scope = sources + (outer if chance(0.6) else [])
    aggregates = chance(0.3)
    items = []
    for at in range(width or R.randint(1, 4)):
        if not width and sources and chance(0.35):
            items.append(
                one("*", "*", *[f"{name}.*" for name in sorted(named(sources))])
            )
            continue
        simple = scope and chance(0.45)
        item = column(scope) if simple else expression(scope, depth, aggregates)
        name = names[at] if names else one(some_name(), f'"c {at}"', *KEYWORDS[:2])
        items.append(
            item + (f"{one(' AS ', ' ')}{name}" if names or chance(0.5) else "")
        )
    sql = f"SELECT {one('', '', '', 'DISTINCT ', 'ALL ')}{', '.join(items)}"
    if text:
        sql += f" FROM {text}"
        if chance(0.55):
            said = condition(scope, 2) if chance(0.85) else expression(scope, 2)
            sql += f" WHERE {said}"
    if scope and chance(0.35 if aggregates else 0.06):
        sql += f" GROUP BY {column(scope)}"
        if chance(0.3):
            said = condition(scope, 1) if chance(0.5) else expression(scope, 1, True)
            sql += f" HAVING {said}"
    elif aggregates and chance(0.05):
        sql += f" HAVING {expression(scope, 1, True)}"
    if re.search(r" OVER \(?w\b", sql):
        sql += f" WINDOW w AS ({one('', window_parts(scope))})"
    return sql


def recursive(name: str, columns: list[str]) -> str:
    """Rows that are calculated from the ones before. There are 20 at most."""
    made = Source(name, columns)

    def step(column: str) -> str:
        return one(
            *[f"{column} + 1", f"{column} * 2", f"{column} / 2", f"-{column}", column],
            *[f"{column} || 'x'", f"coalesce({column}, 0)", f"nullif({column}, 5)"],
            *[expression([made], 1), literal(), f"max({column}, {literal()})"],
        )

    first = ", ".join(expression([], 1) for _ in columns)
    steps = ", ".join(step(column) for column in columns)
    others = one(
        *[""] * 3, ", pet", " JOIN person", f" LEFT JOIN pet ON pet.id = {columns[0]}"
    )
    here = made if others else Source("", columns)
    where = one("", f" WHERE {condition([here], 1)}", f" WHERE {name}.{columns[0]} < 9")
    how = one("UNION", "UNION ALL", "UNION ALL")
    return f"SELECT {first} {how} SELECT {steps} FROM {name}{others}{where} LIMIT 20"


def with_tables(
    depth: int, chances: list[int], outer: list[Source]
) -> tuple[str, list[Source]]:
    withs: list[Source] = []
    parts = []
    for _ in range(R.choice(chances)):
        columns = R.sample(["id", "name", "n"], R.randint(1, 2))
        made = Source(some_name() if chance(0.8) else one("person", "pet"), columns)
        listed = one("", f" ({', '.join(columns)})")
        if chance(0.3):
            body, listed = recursive(made.name, columns), f" ({', '.join(columns)})"
        else:
            body = select(depth - 1, len(columns), outer, columns, withs)
            if re.search(rf"\b{made.name}\b", body, re.IGNORECASE):
                # The table can be recursive, and then it could have rows without end
                body += " LIMIT 20"
        parts.append(f"{made.name}{listed} AS {one('', 'MATERIALIZED ')}({body})")
        withs.append(made)
    start = f"WITH {one('', 'RECURSIVE ')}{', '.join(parts)} " if parts else ""
    return start, withs


def query(depth: int) -> str:
    start, withs = with_tables(depth, [0, 0, 0, 1, 2], [])
    order = one("", "", "", " ORDER BY 1", " ORDER BY 1 DESC LIMIT 3", ending())
    return (
        start + select(depth, R.choice([None, None, None, 1, 2]), withs=withs) + order
    )


def fixed(scope: list[Source], of: str) -> str:
    """A value to which a column of a key can be equal."""
    here = familiar(of)
    known = one("'Ada'", "'5'", "5", "1", ":p1") if chance(0.2) else here
    if not scope:
        return one(
            here, known, f"(SELECT max({R.choice(TABLES['person'])}) FROM person)"
        )
    return one(
        *[here, here, known],
        *[column(scope)] * 4,
        f"+{column(scope)}",
        f"{here} COLLATE {one('NOCASE', 'BINARY', 'RTRIM', 'loosely')}",
        f"{column(scope)} COLLATE {one('NOCASE', 'BINARY', 'loosely')}",
        f"CAST({one(here, column(scope))} AS {R.choice(CASTS)})",
        f"(SELECT max({column(scope)}))",
        f"(SELECT {one('id', 'name', 'code', 'kind')} FROM label ORDER BY 1 LIMIT 1)",
        f"(SELECT max({one('id', 'name', 'alias')}) FROM label)",
        f"(SELECT count(*) FROM pet WHERE pet.owner = {column(scope)})",
        f"(SELECT {one('random()', 'last_insert_rowid()')})",
        f"{one('lower', 'upper', 'abs', 'likely')}({one(here, column(scope))})",
        f"coalesce({column(scope)}, {here})",
        f"iif({condition(scope, 0)}, {here}, {column(scope)})",
        *["random() % 3", "last_insert_rowid()", "TRUE", "NULL"],
    )


def same(scope: list[Source], source: Source) -> str:
    """A condition that's true for the row of a source with some values in its key."""
    pairs = []
    for name in R.choice(source.keys or [[each] for each in source.columns]):
        prefix = f"{source.name}." if source.name else ""
        plain = f"{prefix}{name}"
        here = one(
            *[plain] * 12,
            f"+{plain}",
            f"{plain} COLLATE {one('NOCASE', 'BINARY', 'loosely')}",
            f"CAST({plain} AS TEXT)",
        )
        pairs.append((here, fixed(scope, plain)))
    if len(pairs) > 1 and chance(0.2):
        some, others = zip(*pairs, strict=True)
        sides = [f"({', '.join(some)})", f"({', '.join(others)})"]
        R.shuffle(sides)
        return f"{sides[0]} {one('=', 'IS')} {sides[1]}"
    made = []
    for pair in pairs:
        left, right = R.sample(pair, 2)
        made.append(f"{left} {one('=', '=', '=', '==', 'IS')} {right}")
    return " AND ".join(made)


def keyed_source(alias: str) -> tuple[str, Source]:
    """A table with a key, or a subquery on one."""
    name = one(*KEYS, *["label"] * 6, *["person", "pet"] * 2)
    columns, keys = TABLES[name], KEYS[name]
    if chance(0.88):
        return f"{name} AS {alias}", Source(alias, columns, name in NUMBERED, keys)
    picked = R.sample(columns, R.randint(1, min(3, len(columns))))
    some = ", ".join(picked)
    made = one(
        f"SELECT {some} FROM {name}",
        f"SELECT DISTINCT {some} FROM {name}",
        f"SELECT {some} FROM {name} GROUP BY {some}",
        f"SELECT {some} FROM {name} LIMIT 1",
        f"SELECT {some} FROM {name} GROUP BY {picked[0]}",
    )
    kept = [[each for each in key if each in picked] for key in keys]
    left = [key for key in kept if key] or [picked]
    return f"({made}) AS {alias}", Source(alias, picked, False, left)


def single() -> str:
    """A query with conditions that match at most one row, or almost."""
    text, first = keyed_source("t0")
    sources = [first]
    joins: list[tuple[str, str, str]] = []
    for at in range(1, one(1, 1, 2, 2, 3)):
        more, here = keyed_source(f"t{at}")
        shared = [name for name in here.columns if name in sources[0].columns]
        sources.append(here)
        how = one(*JOINS, *["LEFT JOIN", "RIGHT JOIN", "FULL JOIN"])
        if how == ",":
            joins.append((how, more, ""))
        elif shared and at == 1 and chance(0.2):
            joins.append((how, more, f"USING ({R.choice(shared)})"))
        else:
            said = same(sources, one(here, here, R.choice(sources)))
            if chance(0.2):
                other = same(sources, R.choice(sources))
                said += f" AND {one(other, condition(sources, 0))}"
            joins.append((how, more, f"ON {said}"))
    if len(joins) == 2 and joins[0][0] != "," and chance(0.2):
        # The last two in brackets
        (outer, second, on_outer), (inner, third, on_inner) = joins
        text += f" {outer} ({second} {inner} {third} {on_inner}) {on_outer}"
    else:
        text += "".join(f" {' '.join(join)}" for join in joins)
    parts = [same(sources, R.choice(sources)) for _ in range(one(0, 1, 1, 1, 2))]
    if chance(0.2):
        parts.append(condition(sources, 1))
    where = one(" AND ", " AND ", " AND ", " OR ").join(parts)
    text += f" WHERE {where}" if parts else ""
    if chance(0.12):
        return changing_one(text, sources)
    items = one(
        *["*", "*", "*", f"DISTINCT {column(sources)}, {column(sources)}"],
        f"DISTINCT {column(sources)}",
    )
    group = f" GROUP BY {column(sources)}" if chance(0.1) else ""
    return f"SELECT {items} FROM {text}{group}"


def changing_one(text: str, sources: list[Source]) -> str:
    """A change to at most one row, or almost, with the rest of a query after its FROM."""
    name, key = one(("person", "id"), ("label", "id"), ("label", "code"), ("pet", "id"))
    value = f"(SELECT {column(sources)} FROM {text})"
    other = one(sources[0].name, "'x'", "5")
    return one(
        f"UPDATE {name} SET {key} = {key} WHERE {name}.{key} = {value} RETURNING *",
        f"DELETE FROM {name} WHERE {value} IS {name}.{key} RETURNING *",
        f"INSERT INTO picky (name) SELECT {column(sources)} FROM {text} RETURNING *",
        "INSERT INTO pet (owner, name) SELECT count(*), 'x' "
        f"FROM (SELECT * FROM {text}) RETURNING *",
        f"UPDATE {name} SET {key} = {name}.{key} FROM (SELECT * FROM {text}) AS {other} "
        f"WHERE {name}.{key} = {fixed([], key)} RETURNING {name}.{key}"
        if other == sources[0].name
        else f"UPDATE {name} SET {key} = {key} WHERE {name}.{key} IS {other} RETURNING *",
    )


def narrowing() -> str:
    """A query with a condition that limits its values, and nothing else that's difficult."""
    text, sources = joined(0, [], [])
    said, here, there = condition(sources, 2), column(sources), column(sources)
    return one(
        *[f"SELECT * FROM {text} WHERE {said}"] * 3,
        f"SELECT CASE WHEN {said} THEN {here} ELSE {there} END FROM {text}",
        f"SELECT iif({said}, {here}, {there}), iif({said}, {there}, {here}) FROM {text}",
        f"SELECT count(*), {here}, sum({there}), max({here}) FROM {text} WHERE {said}",
    )


def change() -> str:
    target = table(
        one(
            *["person", "pet", "gaps", "other", "keyed", "loose", "named"],
            *["label", "picky", "guarded"],
        )
    )
    columns = [name for name in target.columns if name not in COMPUTED]
    start, withs = with_tables(1, [0, 0, 0, 0, 1], [])
    returned = [
        one(
            *["*", column([target]), *[expression([target], 2)] * 3],
            f"{one('coalesce', 'max', 'min')}({column([target])}, {column([target])})",
        )
        for _ in range(3)
    ]
    returning = f" RETURNING {', '.join(returned)}"
    kind = one("INSERT", "INSERT", "UPDATE", "DELETE")
    if kind == "INSERT":
        kind = one("INSERT", "INSERT OR IGNORE", "INSERT OR REPLACE", "REPLACE")
        some = R.sample(columns, R.randint(1, len(columns)))
        row = f"({', '.join(expression([], 1) for _ in some)})"
        excluded = [target, Source("excluded", target.columns)]
        stored = f"{R.choice(columns)} = {expression(excluded, 1)}"
        rows = one(
            f"VALUES {row}",
            f"VALUES {row} ON CONFLICT DO NOTHING",
            f"VALUES {row} ON CONFLICT ({columns[0]}) DO UPDATE SET {stored}",
            select(1, len(some), withs=withs),
        )
        return f"{start}{kind} INTO {target.name} ({', '.join(some)}) {rows}{returning}"
    where = one("", f" WHERE {condition([target], 1)}")
    if kind == "DELETE":
        return f"{start}DELETE FROM {target.name}{where}{returning}"
    more, others = joined(1, withs, []) if chance(0.4) else ("", [])
    if target.name in named(others):
        more, others = "", []
    some = R.sample(columns, R.randint(1, min(3, len(columns))))
    from_all = [target, *others]
    stored = ", ".join(f"{name} = {expression(from_all, 1)}" for name in some)
    if chance(0.15):
        values = ", ".join(expression(from_all, 1) for _ in some)
        stored = f"({', '.join(some)}) = ({one(values, select(0, len(some)))})"
    how = one("", "OR IGNORE ", "OR REPLACE ")
    using = f" FROM {more}" if more else ""
    return f"{start}UPDATE {how}{target.name} SET {stored}{using}{where}{returning}"


if __name__ == "__main__":
    R.seed(int(sys.argv[1]))
    for _ in range(int(sys.argv[2])):
        kind = R.random()
        PARAMETERS.update(made=0, chance=one(0.0, 0.0, 0.1, 0.4))
        if kind < 0.2:
            print(change())
        elif kind < 0.35:
            print(narrowing())
        elif kind < 0.6:
            print(single())
        else:
            print(query(R.choice([1, 1, 2, 2, 3])))
