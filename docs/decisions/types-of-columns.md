# What a column can hold

SQLite has no types for expressions. A value has one of five storage classes,
and `coalesce(year, title)` can have a different one in each row. The tool works
out which classes are possible for a column, and gives it a type if there's only
one.

## Everything that's possible

For each expression, `infer` has a `Possible`: the classes that it can have, and
whether it can be NULL. It starts from the tables. A column of a STRICT table
has one class, and one of any other table could hold anything. `possible` knows
what each operator makes of its operands, and `functions` what SQLite's
functions give. Something that neither knows could be anything.

So a gap in the tool can only make it ask for a type that it could have found.

## The range of an INTEGER

SQLite makes a REAL of a sum that doesn't fit into 64 bits. That gives `id + 1`
two possible types. A `Possible` therefore has the least and the greatest
INTEGER that a value can be, so that `count(*) + 1` and `length(name) * 2` have
one type. Leaving the REAL out would be simpler, and would be wrong for a few
values.

## What a CHECK says

SQLite rejects a row if the condition of a `CHECK` is false, and lets it in if
that's true or NULL. `checks` reads the conditions of a table and narrows the
`Possible` of its columns. After `CHECK (page BETWEEN 1 AND 1000)`, `page + 1`
is an INTEGER, and `CHECK (typeof(size) = 'real')` gives a type to a column of a
table that isn't STRICT.

It knows comparisons with literals, `IN`, `BETWEEN`, `IS`, `typeof`, and `AND`
and `OR` between them. It can leave out a part that it doesn't know, because
both sides of an `AND` hold by themselves. An `OR` only says something of a
column that's on both sides.

How SQLite stores and compares a value matters here too:

- With the collation `NOCASE`, `kind = 'a'` is true for `A` as well.
- In a column without a type, `1.0` gets past `CHECK (x IN (0, 1))`.
- SQLite 3.55 lets the REAL `-0.0` into an INTEGER column of a table that isn't
  STRICT, and 3.46 made it the INTEGER 0. So there, `IN (0, 1)` doesn't show
  that the column holds an INTEGER, and `typeof(x) = 'integer'` does.

`tests/checks.cinch` puts 66 values into columns of 25 kinds with 133 conditions
each, and compares what SQLite lets in with what the tool says.

## What conditions say

A row only passes `WHERE year > 1990` if the comparison is true, and with a NULL
it isn't. So `infer` finds three lists of facts for each expression: what's
known of the columns in it if it's true, if it's false, and if it isn't NULL.
`AND`, `OR` and `NOT` combine them. They count for the rows of a query, for the
branches of a `CASE`, and for the rows that a join has matched.

If an outer join has left one side without a row, all columns of that side are
NULL. So one of them that isn't NULL shows that the row was there, and that the
condition of the join was true.

## Rows that are always there

A query in brackets is NULL if it has no row. `infer` knows of each query
whether it always has one: `SELECT count(*) FROM pet` does, unless there's a
`GROUP BY`, a `HAVING` or a `LIMIT 0`. It also has to know which query an
aggregate belongs to, which can be one further out.

## Tables that a statement makes

A table of a `WITH` can read from itself. The tool takes it to be empty at
first, and goes through its queries until nothing changes. A number that's still
growing after a few rounds could be any INTEGER, or a REAL.

## Why it's from SQLite's source

The documentation leaves out much of this, such as that
`RETURNING coalesce(size, 0)` gives back a REAL column's `2.0` as the INTEGER 2.
The rules are from the source and from trying, and `test:random` compares them
with what SQLite does.

sqlx, a library for Rust, reads the bytecode that `EXPLAIN` prints instead. That
has SQLite's own view of a statement, but it changes with the indexes and with
the version of SQLite, and so could the types of a program.
