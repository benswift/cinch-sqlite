# Types of columns

Expressions have no types in SQLite. A value has one of five storage classes,
and for `coalesce(year, title)`, that can be a different one in each row. The
possible classes of each column are inferred by the checker, and if there's only
one, the column has a type.

## Possible storage classes

In `infer`, there's a `Possible` for each expression: the classes that its value
can have, and whether it can be `NULL`. The inference starts with the tables. A
column of a `STRICT` table has one class, and any class is possible for a column
of a table that isn't `STRICT`. The rules for operators are in `possible`, and
those for SQLite's functions in `functions`. If there's no rule for an
expression, any class is possible.

So if a rule is missing in the checker, the only consequence is that a type has
to be declared that could have been inferred.

## The range of an `INTEGER`

In SQLite, a sum that doesn't fit into 64 bits is a `REAL`. So there are two
possible types for `id + 1`. For this reason, a `Possible` also contains the
smallest and the largest `INTEGER` that a value can be, so that there's only one
type for `count(*) + 1` and `length(name) * 2`. Ignoring the `REAL` would be
simpler, but wrong for a few values.

## `CHECK` constraints

A row is rejected by SQLite if the condition of a `CHECK` constraint is false,
and accepted if it's true or `NULL`. In `checks`, the conditions of a table are
used to narrow the `Possible` of its columns. After
`CHECK (page BETWEEN 1 AND 1000)`, `page + 1` is an `INTEGER`, and after
`CHECK (typeof(size) = 'real')`, a column has a type even if its table isn't
`STRICT`.

Comparisons with literals, `IN`, `BETWEEN`, `IS` and `typeof` are supported, and
`AND` and `OR` between them. Any other part of an `AND` can be ignored, because
a row is rejected if either side is false. With an `OR`, something is only known
about a column that occurs on both sides.

It also matters how values are stored and compared in SQLite:

- With the collation `NOCASE`, `kind = 'a'` is true for `A` as well.
- In a column without a type, `1.0` is accepted by `CHECK (x IN (0, 1))`.
- In SQLite 3.55, the `REAL` `-0.0` can be stored in an `INTEGER` column of a
  table that isn't `STRICT`, whereas in 3.46 it was converted to the
  `INTEGER` 0. So for such a table, it doesn't follow from `IN (0, 1)` that the
  column contains an `INTEGER`, but it follows from `typeof(x) = 'integer'`.

In `tests/checks.cinch`, 66 values are inserted into columns of 25 kinds with
133 conditions each, and the rows accepted by SQLite are compared with the
inferred types.

## Conditions

A row is only selected by `WHERE year > 1990` if the comparison is true, and for
`NULL` it isn't. So three lists of facts are inferred for each expression:
what's known about the columns in it if it's true, if it's false, and if it
isn't `NULL`. They're combined for `AND`, `OR` and `NOT`. They apply to the rows
of a query, to the branches of a `CASE`, and to the matching rows of a join.

If there's no matching row on one side of an outer join, all columns of that
side are `NULL`. So if one of them isn't `NULL`, there was a matching row, and
the condition of the join was true.

## Subqueries

The value of a query in brackets is `NULL` if it has no row. So it's also
inferred for each query whether it always has one: `SELECT count(*) FROM pet`
does, unless there's a `GROUP BY`, a `HAVING` or a `LIMIT 0`. For this, the
query that an aggregate belongs to has to be found as well, which can be an
outer one.

## Recursive tables

A table in a `WITH` clause can be recursive. It's assumed to be empty at first,
and the types of its queries are inferred again until nothing changes. If the
range of a number is still growing after a few rounds, any `INTEGER` is
possible, and a `REAL` as well.

## Sources of the rules

Much of this is missing in SQLite's documentation, such as that the result of
`RETURNING coalesce(size, 0)` is the `INTEGER` 2 for a `REAL` column with the
value `2.0`. The rules are based on SQLite's source code and on experiments, and
they're compared with the behaviour of SQLite in `test:random`.

In SQLx, a library for Rust, the bytecode from `EXPLAIN` is used instead. This
is SQLite's own representation of a statement, but it changes with the indexes
and with the version of SQLite, and so could the types in a program.
