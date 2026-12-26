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

## Statement files

A statement begins with a comment that names it and ends at the next name:

```sql
-- name: busiest
-- takes: least INTEGER, since INTEGER?
-- gives: messages INTEGER
SELECT person.name, count(*) AS messages FROM …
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

| the column is                                           | its type           | can it be NULL                   |
| ------------------------------------------------------- | ------------------ | -------------------------------- |
| a column of a table, by its name alone                  | the table's        | as in the table, except as below |
| `count(…)` or `EXISTS (…)`, and nothing more            | `INTEGER`          | no                               |
| a table's column through a view, a subquery or a `WITH` | the table's        | taken to be possible             |
| anything else that's computed                           | you have to say it | you have to say it               |

A column can be NULL although the table says `NOT NULL`:

- in a statement with an outer join
- beside an aggregate such as `max(year)` without a `GROUP BY`, which gives a
  row even if there are none in the table

You have to say the type if a row can come from several places, of which SQLite
reports only one: with `UNION`, `INTERSECT`, `EXCEPT` or `VALUES`.

`-- gives:` can also correct what the tool assumes, as in `-- gives: name TEXT`
for a column that's never NULL in this join. It can't contradict the table. The
tool doesn't check what you write there, and reading a row fails if it isn't
true.

## Types of parameters

| the parameter                                                                           | its type     | can it be NULL       |
| --------------------------------------------------------------------------------------- | ------------ | -------------------- |
| is compared with a column by `=`, `<>`, `<`, `>=` and so on, `BETWEEN` or `IN (:a, :b)` | the column's | no                   |
| is compared by `IS` or `IS NOT`                                                         | the column's | yes                  |
| is stored in a column, in `VALUES (…)` or `SET column = :x`                             | the column's | if the column can be |
| follows `LIKE`, `GLOB`, `MATCH` or `REGEXP`                                             | `TEXT`       | no                   |
| follows `LIMIT` or `OFFSET`                                                             | `INTEGER`    | no                   |

The parameter and the column have to stand there by themselves. In
`id = :id + 1` or `lower(name) = :name` you have to say the type, and also for
every parameter of a statement with a `WITH`. A parameter that's used twice
needs the same type in both places.

`-- takes:` can allow NULL in a comparison, where it matches nothing. For
`LIMIT` and `OFFSET` it can't, because SQLite reports an error there. It can
also ask for another type that SQLite takes there: `REAL` to compare with an
`INTEGER` column, `INTEGER` for a `REAL` column, `UTF8` for `TEXT`, and `ANY`.

Several parameters all need names, as in `:id`. One can be a `?`.

A parameter is one value. To pass a list, encode it as JSON:

```sql
-- name: books-with
-- takes: ids TEXT
SELECT title FROM book WHERE id IN (SELECT value FROM json_each(:ids));
```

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
- How many rows a statement gives. You choose between `query`, `query-opt`,
  `query-one` and `query-unique`.
- `CHECK` constraints and foreign keys don't change a type.
