# Types of parameters

Any value can be passed as a parameter in SQLite. In `id = :id`, a `TEXT` is
converted to a number if possible, and in `lower(:name)`, an `INTEGER` is
converted to `TEXT`. So in contrast to a column, there's never only one possible
type, and the one that you mean has to be found.

## The purpose of a parameter

In `parameters`, the tree of a statement is traversed from the top, together
with the purpose of each expression. In `name = coalesce(:name, 'x')`, the
`coalesce` is compared with a `TEXT` column. Its result can be any of its
arguments, so `:name` is a `TEXT` as well.

If any type is possible for the result, the other expressions beside the
parameter are used: in `SELECT coalesce(:year, year)`, it's an `INTEGER`.

A wrong guess is inconvenient, and can be corrected with `-- takes:`. The type
of a column can't be wrong because of it, because only a value of the type that
was used for the columns is accepted by the compiler. So a type is inferred if
it's the right one in nearly every statement, and has to be declared if there
are two, as in `year * :factor`.

## Types that are errors

If a `TEXT` is compared with an `INTEGER` column, and can't be converted to a
number, it isn't equal to any value. So it's an error to declare a `TEXT` there
with `-- takes:`, or a type that can't be stored in a `STRICT` column. In a
calculation or a function of SQLite, any type is possible, because the value is
converted. This isn't done for application-defined functions, so any other type
is an error there.

Any value can be stored in a column of a table that isn't `STRICT`, so the type
has to be declared if the column is part of the result of a statement. For a
parameter, the declared type of the column is used, because that's what was
intended there. Any type can still be declared with `-- takes:`.

## Custom types

If the column has a [custom type](own-types.md), so does the parameter. In
`author = :author`, it's an `AuthorId`, and in `WHERE :all OR year > 1990`, it's
a `Bool`. A parameter that's used with two such types is an error, because
mistakes couldn't be found by the compiler any more. In that case, declare the
type with `-- takes:`.

## NULL

With an `Option`, mistakes would go unnoticed where `NULL` has no effect. In
`name = :name`, `NULL` isn't equal to any name, not even to a missing one, and
the statement returns no rows. So a parameter can only be `NULL` where that has
an effect: in a column that can be `NULL`, in an argument that's declared with a
question mark, and with `IS`, `IS NULL`, `coalesce` or `ifnull`.
