# What SQL the tool knows

`cinch-sqlite` gives your schema and statements to SQLite, so it accepts the
syntax and functions of the SQLite that it's linked with, and reports the same
errors. This page is about the rest: how to write the files, which types the
tool can tell by itself, and which it asks for.

## Schema files

The tool runs them in the order in which you name them, on an empty database in
memory. They can have tables, views, indexes, triggers, virtual tables and rows.

A column has a known type if its table is `STRICT`, because SQLite then stores
nothing else there. In other tables, and in virtual tables such as those of
FTS5, only the row's number has one.

A `CHECK` constraint can say more of a column. With
`CHECK (page BETWEEN 1 AND 1000)`, `page + 1` is an `INTEGER`, and
`CHECK (typeof(size) = 'real')` gives a type to a column of a table that isn't
`STRICT`. The tool reads
[comparisons with literals](decisions/types-of-columns.md#what-a-check-says).

## Statement files

A statement begins with a comment that names it and ends at the next name:

```sql
-- name: sizes
-- takes: factor INTEGER
-- gives: size INTEGER, note TEXT?
SELECT name, size * :factor AS size, extra ->> 'note' AS note FROM file;
```

| comment     | what it says                                                                                                |
| ----------- | ----------------------------------------------------------------------------------------------------------- |
| `-- name:`  | the statement's name in Cinch: small letters, digits and dashes                                             |
| `-- takes:` | what parameters hold. One parameter needs no name: `-- takes: INTEGER`                                      |
| `-- gives:` | what columns hold, in the same way                                                                          |
| `-- row:`   | the name of its rows. Statements with the same `-- row:` and columns share a type                           |
| `-- table:` | tables whose types you want, as in `-- table: person, pet`. It stands by itself and belongs to no statement |

You only have to say what the tool can't tell. Any other comment is only a
comment.

| type      | in Cinch                                                        |
| --------- | --------------------------------------------------------------- |
| `INTEGER` | `I64`. `INT` is the same                                        |
| `REAL`    | `F64`                                                           |
| `TEXT`    | `String`                                                        |
| `BLOB`    | `Bytes`                                                         |
| `ANY`     | `Value`, which can be any of the five things that SQLite stores |
| `UTF8`    | `Bytes`, stored as text without a check. For parameters only    |

With a question mark it can be NULL: `INTEGER?` is an `Option I64`.

A statement can be a `SELECT`, `VALUES`, `INSERT`, `REPLACE`, `UPDATE` or
`DELETE`, with or without `WITH` and `RETURNING`. For `CREATE` and the like
there's `exec-script`, for settings `pragma`, and for `BEGIN` the functions
`transaction`, `read-transaction` and `savepoint`.

## Types of columns

The tool works out what a column can hold from the tables, the calculations and
SQLite's functions, also through views, subqueries, `WITH`, `UNION` and
`RETURNING`. [What a column can hold](decisions/types-of-columns.md) has the
reasoning.

A column can be NULL if the table allows it, and in two more cases:

- An outer join can leave its side without a row.
- There's an aggregate such as `max(year)` and no `GROUP BY`. That gives a row
  even if the table has none, and then `max(year)` and the columns beside it are
  NULL. `count(…)` never is.

It can't be NULL where a condition rules that out. In
`SELECT year FROM book WHERE year > 1990`, a row without a year isn't there. The
same goes for `IS NOT NULL`, for the condition of a join, and inside a `CASE`.

If a column can have more than one type, you have to say which it is. The
message has the reason:

```
statements.sql:12: next-page: column "next" can be INTEGER or REAL, because a result that's too large for an INTEGER is a REAL. Say what it holds, as in "-- gives: next INTEGER"
```

| the column is                                                                  | why its type isn't clear                                                                                           |
| ------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------ |
| `page + 1`, `-page` or `page * 10`                                             | SQLite makes a REAL of a result that's too large. After `WHERE page BETWEEN 1 AND 1000` it can't be, so it's clear |
| `coalesce(year, 'unknown')`, or a `CASE` or `UNION` of different types         | it can be either                                                                                                   |
| from a table that isn't `STRICT`, or a virtual table                           | it could hold anything that its `CHECK`s let in                                                                    |
| a value from JSON, as in `json_extract(…)`                                     | it can be an INTEGER, a REAL or a TEXT                                                                             |
| a number that's read from text, as in `name + 1`                               | it can be an INTEGER or a REAL. A `CAST` says which                                                                |
| a function that isn't SQLite's own                                             | the tool doesn't know it                                                                                           |
| `*`, with a join in brackets that has `USING` or `NATURAL` and isn't the first | SQLite puts these columns in an order of its own. Name them                                                        |
| an expression with a `REAL` column in `RETURNING`, as in `coalesce(size, 0.5)` | SQLite gives back a whole number as an INTEGER there. The column by itself is a REAL                               |
| always `NULL`                                                                  | it has no type                                                                                                     |

`-- gives:` can also correct what the tool finds, as in `-- gives: name TEXT`
for a column that's never NULL for a reason that isn't in the SQL. It can only
name a type that's possible there. The tool doesn't check the rest of what you
write, and reading a row fails if it isn't true.

## Types of parameters

SQLite doesn't say what a parameter holds. The tool gives it the type of what
it's for:

| the parameter                                                                            | its type                                                                         |
| ---------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- |
| is stored in a column, by an `INSERT` or an `UPDATE`                                     | the column's                                                                     |
| is compared by `=`, `<`, `IS`, `BETWEEN`, `IN (…)` and so on                             | that of the other side, such as `name`, `length(name)` or a subquery             |
| is one of several values, as in `coalesce(:name, name)`, `max(size, :least)` or a `CASE` | that of the others                                                               |
| is an argument of a function, as in `substr(name, :from, :size)`                         | what the function takes there                                                    |
| is in a calculation, as in `price < :most * 1.1` or `year - :years`                      | `REAL` or `INTEGER`: what the result has to be, or else that of the other number |
| stands beside `LIKE`, `GLOB`, `MATCH` or `\|\|`                                          | `TEXT`                                                                           |
| follows `LIMIT` or `OFFSET`, or is a condition, as in `WHERE :all OR year > 1990`        | `INTEGER`                                                                        |
| is in a `CAST`                                                                           | the type that the `CAST` names                                                   |

For a column of a table that isn't `STRICT`, the declared type counts.

A parameter that's used in several places needs the same type in all of them.
Functions and calculations only count if there's nothing else, because SQLite
turns any value into what they take.

A parameter can be NULL if the statement stores it in a column that can be, or
if it looks for a NULL, as in `nick IS :nick`, `:name IS NULL OR name = :name`
or `coalesce(:name, name)`. With `=` a NULL matches nothing, so there it can't
be.

You have to say the type if nothing in the statement does:

| the parameter                                        | why its type isn't clear                                                      |
| ---------------------------------------------------- | ----------------------------------------------------------------------------- |
| `year * :factor` or `year / :by`                     | it can be an INTEGER or a REAL. The same goes for `:page + 1` as a column     |
| `length(:x)`, `date(:at)` or `json_object('at', :x)` | the function takes several types. In `date(:at, 'unixepoch')` it's an INTEGER |
| `SELECT :x`, or only `:x IS NULL`                    | nothing says what it's for                                                    |

`-- takes:` can also change what the tool finds. It can allow a NULL, as in
`-- takes: name TEXT?`, except where SQLite reports an error: for `LIMIT`,
`OFFSET` and a column that's `NOT NULL`. And it can ask for another type that
SQLite takes there: `REAL` to compare with an `INTEGER` column, `INTEGER` for a
`REAL` column, `UTF8` for `TEXT`, and `ANY`.

Several parameters all need names, as in `:id`. One can be a `?`.

A parameter is one value. To pass a list, encode it as JSON:

```sql
-- name: books-with
SELECT title FROM book WHERE id IN (SELECT value FROM json_each(:ids));
```

## How many rows

The tool works out how many rows a statement can give, and that decides which
functions can run it:

| functions                                            | the statement                                                                                                            |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------ |
| `query-one`                                          | always gives one row: it has an aggregate and no `GROUP BY` or `HAVING`, or it's an `INSERT` of one row with `RETURNING` |
| `query-opt`, `query-each`                            | never gives a second row: it looks for one by a key, as in `WHERE id = :id`, it has `LIMIT 1`, or `query-one` can run it |
| `query`, `query-fold`, `open-cursor`, `query-unique` | is any that has columns                                                                                                  |
| `exec`, `exec-count`, `exec-each`                    | has no columns                                                                                                           |

A key is the number of a row, the primary key, or all columns of a `UNIQUE`
constraint or index. What it's compared with has to be the same for every row,
such as a parameter or a column of another row that's found by its key. That
works through joins, views and subqueries as well.
[How many rows a statement gives](decisions/how-many-rows.md) has the reasoning,
and the cases where a key isn't enough.

If a statement can only give one row for a reason that the tool doesn't see, use
`query-unique`. It fails unless there's exactly one. If any of several rows will
do, say so with `LIMIT 1`.

## Names in Cinch

| in the files        | in Cinch                                                                                                                                                       |
| ------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `-- name: books-by` | `books-by`, with the types `BooksByParams` and `BooksByRow` if it has several parameters or columns                                                            |
| `-- row: person`    | `PersonRow` for the rows                                                                                                                                       |
| `-- table: person`  | `PersonRow`, `PersonNew` for `insert`, `PersonChange` for `update`, `person-table`, `person-unchanged`, and `PersonKey` if the primary key has several columns |
| the schema          | `schema`, the text of the schema files                                                                                                                         |

- `is_read` and `isRead` are the field `is-read`, and `pet_owner` begins the
  types `PetOwnerRow` and so on.
- A name that Cinch reserves gets `-col` after it: `where` is `where-col`.
- Cinch has no digit after a dash, so `line_2` is `line2`.
- If two columns of a table would be the same field, the later one gets its
  place in the table as well, as in `name-c3`.

Two statements or tables can't have the same names in Cinch. The tool reports
it.

## Not supported

- SQL functions that a program adds at run time. The library can't add any yet,
  and the tool wouldn't know them.
- Attached databases. The tool knows only the tables of your schema.
- Foreign keys don't change a type.
