# What a parameter holds

SQLite takes any value for a parameter. In `id = :id` it reads a text as a
number if it can, and `lower(:name)` makes a text of an INTEGER. So there's no
type that is the only one possible, as there can be for a column. The tool has
to find the one that you mean.

## What it's for

`parameters` goes down the tree of a statement, and takes along what each
expression is for. In `name = coalesce(:name, 'x')`, the `coalesce` is compared
with a TEXT column. Its result can be any of its arguments, so `:name` is for a
TEXT as well.

If the result can be anything, the expressions beside the parameter count: in
`SELECT coalesce(:year, year)` it's an INTEGER.

A wrong guess is a nuisance, and `-- takes:` corrects it. It can't make the type
of a column wrong, because the compiler makes the program pass a value of the
type that the tool has used for the columns. So the tool gives a type where
nearly every statement means the same one, and asks where there are two, as in
`year * :factor`.

## Where another type is a mistake

A text that's compared with an INTEGER column finds nothing if SQLite can't read
it as a number. So the tool reports an error if `-- takes:` says TEXT there, and
also for a type that a STRICT column can't store. For a calculation or a
function of SQLite's any type will do, because SQLite turns the value into what
it needs. It doesn't do that for a function of the program's, so there another
type is an error.

A column of a table that isn't STRICT can hold any value, so the tool asks what
a statement gives from it. For a parameter its declared type is enough: it's
what the author wanted there. `-- takes:` can still say anything.

## Types of the program

If the column has [a type of the program](own-types.md), the parameter has it
too. In `author = :author` it's an `AuthorId`, and in
`WHERE :all OR year > 1990` it's a `Bool`. A parameter that's used with two such
types is an error, because the compiler couldn't find a mistake there any more.
`-- takes:` settles it.

## NULL

An `Option` where a NULL does nothing would hide mistakes. In `name = :name` a
NULL is equal to no name, not even to a missing one, and the statement gives no
rows. So a parameter can only be NULL where that has an effect: in a column that
can be NULL, and where the statement looks for one, with `IS`, `IS NULL`,
`coalesce` or `ifnull`.
