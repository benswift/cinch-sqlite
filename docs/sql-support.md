# SQL support

The schema and the statements are compiled by the version of SQLite that
`cinch-sqlite` is linked with, so you can use the syntax and the functions of
this version, and the errors are those of SQLite. This page is about the rest:
how to write the files, which types are inferred, and which have to be declared.

## Schema files

The schema files are run on an empty in-memory database, in the order of the
command line. They can contain tables, views, indexes, triggers, virtual tables
and rows.

The type of a column is known if its table is `STRICT`, because no other type
can be stored there. In other tables, and in virtual tables such as those of
FTS5, only the type of the rowid is known.

More can be inferred from a `CHECK` constraint. With
`CHECK (page BETWEEN 1 AND 1000)`, `page + 1` is an `INTEGER`, and with
`CHECK (typeof(size) = 'real')`, a column has a type even if its table isn't
`STRICT`. Only
[comparisons with literals](decisions/types-of-columns.md#check-constraints) are
supported.

## Statement files

Each statement starts with a comment that contains its name, and ends at the
next name:

```sql
-- name: sizes
-- takes: factor INTEGER
-- gives: size INTEGER, note TEXT?
SELECT name, size * :factor AS size, extra ->> 'note' AS note FROM file;
```

| comment        | meaning                                                                                                                                                |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `-- name:`     | the name of the statement in Cinch: lower-case letters, digits and dashes                                                                              |
| `-- takes:`    | the types of parameters. For a single parameter, the name can be left out: `-- takes: INTEGER`                                                         |
| `-- gives:`    | the types of columns, in the same form                                                                                                                 |
| `-- row:`      | the name of the type of the rows. Statements with the same `-- row:` and the same columns share a type                                                 |
| `-- table:`    | the tables for which types are generated, as in `-- table: person, pet`. It isn't part of a statement                                                  |
| `-- type:`     | the type of a column in a table, as in `-- type: person.id PersonId`. It isn't part of a statement, and applies to all files                           |
| `-- enum:`     | an enum to be generated from the strings that are allowed in a column, as in `-- enum: person.state State`                                             |
| `-- function:` | a function that's written in Cinch, as in `-- function: slug(TEXT) TEXT`. It isn't part of a statement, and applies to all files, including the schema |

You only have to declare what can't be inferred. There are more comments for
[aggregates and window functions](#aggregates-and-window-functions) and for
[collations](#collations). All others are ignored.

| type      | in Cinch                                                       |
| --------- | -------------------------------------------------------------- |
| `INTEGER` | `I64`. `INT` is the same                                       |
| `REAL`    | `F64`                                                          |
| `TEXT`    | `String`                                                       |
| `BLOB`    | `Bytes`                                                        |
| `ANY`     | `Value`, for any of SQLite's five storage classes              |
| `UTF8`    | `Bytes`, stored as `TEXT` without a check. Only for parameters |

With a question mark, `NULL` is allowed: `INTEGER?` is an `Option I64`. Any
other name in the form of a Cinch type is a [custom type](#custom-types).

A statement can be a `SELECT`, `VALUES`, `INSERT`, `REPLACE`, `UPDATE` or
`DELETE`, with or without `WITH` and `RETURNING`. Use `exec-script` for `CREATE`
and similar statements, `pragma` for settings, and the functions `transaction`,
`read-transaction` and `savepoint` in place of `BEGIN`.

## Types of columns

The types of the result columns are inferred from the tables, the calculations
and SQLite's functions, also through views, subqueries, `WITH`, `UNION` and
`RETURNING`. For the reasoning, see
[Types of columns](decisions/types-of-columns.md).

A result column can be `NULL` if the column in the table can be, or if the
result of an expression can be, as in a division by zero or a `CASE` without an
`ELSE`. There are two more cases:

- With an outer join, there may be no row on one side.
- With an aggregate such as `max(year)` and no `GROUP BY`, there's a row in the
  result even if the table is empty. Then `max(year)` and the columns beside it
  are `NULL`. `count(…)` never is.

A result column can't be `NULL` where that's ruled out by a condition. For
example, rows without a year aren't in the result of
`SELECT year FROM book WHERE year > 1990`. The same applies to `IS NOT NULL`, to
the condition of a join, and inside a `CASE`.

If several types are possible for a column, you have to declare one. The reason
is part of the error message:

```
statements.sql:12: next-page: column "next" can be INTEGER or REAL, because a result that's too large for an INTEGER is a REAL. Declare the type, as in "-- gives: next INTEGER"
```

| column                                                                         | why the type isn't clear                                                                                                           |
| ------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------------------------- |
| `page + 1`, `-page` or `page * 10`                                             | in SQLite, a result that's too large is a `REAL`. After `WHERE page BETWEEN 1 AND 1000`, that isn't possible, so the type is clear |
| `coalesce(year, 'unknown')`, or a `CASE` or `UNION` of different types         | it can be either                                                                                                                   |
| from a table that isn't `STRICT`, or a virtual table                           | any value that's allowed by the `CHECK` constraints is possible. Use `-- type:` to declare the type once for all statements        |
| a value from JSON, as in `json_extract(…)`                                     | it can be an `INTEGER`, a `REAL` or a `TEXT`                                                                                       |
| a number that's converted from a string, as in `name + 1`                      | it can be an `INTEGER` or a `REAL`. Use a `CAST` to choose one                                                                     |
| a function that's newer than `cinch-sqlite`, or one such as `fts5_locale(…)`   | the type of the result isn't known                                                                                                 |
| `*`, with a join in brackets that has `USING` or `NATURAL` and isn't the first | these columns are in an unusual order in SQLite. Name them                                                                         |
| an expression with a `REAL` column in `RETURNING`, as in `coalesce(size, 0.5)` | in SQLite, the result is an `INTEGER` there if it's a whole number. The column by itself is a `REAL`                               |
| always `NULL`                                                                  | it has no type                                                                                                                     |

You can also use `-- gives:` to correct an inferred type, as in
`-- gives: name TEXT` for a column that's never `NULL` for a reason that isn't
in the SQL. The declared type has to be possible there. Nothing else about the
declaration is checked, and if it's wrong, reading a row fails.

## Types of parameters

In SQLite, a parameter has no type. The type in Cinch is inferred from the
purpose of the parameter:

| parameter                                                                             | type                                                                                                |
| ------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------- |
| stored in a column, by an `INSERT` or an `UPDATE`                                     | the type of the column                                                                              |
| compared with `=`, `<`, `IS`, `BETWEEN`, `IN (…)` and so on                           | the type of the other side, such as `name`, `length(name)` or a subquery                            |
| one of several values, as in `coalesce(:name, name)`, `max(size, :least)` or a `CASE` | the type of the others                                                                              |
| an argument of a function, as in `substr(name, :from, :size)`                         | the type that's intended for this argument, here `INTEGER`                                          |
| in a calculation, as in `price < :most * 1.1` or `year - :years`                      | `REAL` or `INTEGER`: the type that's required for the result, or otherwise that of the other number |
| beside `LIKE`, `GLOB`, `MATCH` or `\|\|`                                              | `TEXT`                                                                                              |
| after `LIMIT` or `OFFSET`                                                             | `INTEGER`                                                                                           |
| a condition, as in `WHERE :all OR year > 1990`                                        | `Bool`                                                                                              |
| in a `CAST`                                                                           | the type in the `CAST`                                                                              |

For a column of a table that isn't `STRICT`, the declared type is used.

If a parameter is used in several places, the type has to be the same in all of
them. Functions and calculations only count if there's nothing else, because any
value is converted there by SQLite.

A parameter can be `NULL` if it's stored in a column that can be `NULL`, or if
`NULL` has a meaning in the expression, as in `nick IS :nick`,
`:name IS NULL OR name = :name` or `coalesce(:name, name)`. With `=`, nothing
matches `NULL`, so it isn't allowed there.

You have to declare the type if it can't be inferred from the statement:

| parameter                                            | why the type isn't clear                                                            |
| ---------------------------------------------------- | ----------------------------------------------------------------------------------- |
| `year * :factor` or `year / :by`                     | it can be an `INTEGER` or a `REAL`. The same applies to `:page + 1` as a column     |
| `length(:x)`, `date(:at)` or `json_object('at', :x)` | the argument can have several types. In `date(:at, 'unixepoch')`, it's an `INTEGER` |
| `SELECT :x`, or only `:x IS NULL`                    | no purpose can be found in the statement                                            |

You can also use `-- takes:` to change an inferred type. `NULL` can be allowed,
as in `-- takes: name TEXT?`, except where it's an error in SQLite: for `LIMIT`,
`OFFSET` and a column that's `NOT NULL`. Another type can be declared if it's
accepted there by SQLite: `REAL` for a comparison with an `INTEGER` column,
`INTEGER` for a `REAL` column, `UTF8` for `TEXT`, and `ANY`.

If there are several parameters, all of them have to be named, as in `:id`. A
single one can be a `?`.

A parameter is a single value. To pass a list, encode it as JSON:

```sql
-- name: books-with
SELECT title FROM book WHERE id IN (SELECT value FROM json_each(:ids));
```

## Custom types

With `-- type: author.id AuthorId`, the type of `author.id` is `AuthorId`
everywhere: in the rows of the table, in the results of statements, and for a
parameter that's stored in the column or compared with it. An instance of
`Stored` is required for the conversion to and from one of SQLite's storage
classes. It can be derived for a type that wraps an `I64`, an `F64`, a `String`,
a `Bytes` or a `Value`:

```cinch
data AuthorId
  | AuthorId I64
  deriving (Stored)
```

For any other type, write the two functions. Here, a date is stored as a number
of days:

```cinch
-- | A date that's stored as the number of days since 1970.
data Day
  | Day Date

instance Stored Day I64
  to-stored (Day one) = date/to-epoch-days one
  from-stored days = option/map (\one -> Day one) (date/from-epoch-days days)
```

The types that are named in the files have to be defined in the module with the
`snapshot`, or imported there. Three types are already available, and don't have
to be defined or imported:

| type       | in SQLite                                                                                                                                      |
| ---------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `Bool`     | the `INTEGER` 0 or 1                                                                                                                           |
| `Date`     | a `TEXT` such as `2026-12-27`, the format of `date()`. In Cinch, it's the type from `data/time/date`                                           |
| `DateTime` | a `TEXT` such as `2026-12-27 10:30:00`, the format of `datetime()` and `CURRENT_TIMESTAMP`. In Cinch, it's the type from `data/time/date-time` |

If the storage class of a column isn't guaranteed by SQLite, declare it too, as
in `-- type: visit.reader INTEGER AS AuthorId`. This isn't required for the
three types above.

These rules apply:

- A foreign key has the type of the column that it refers to. With
  `author INTEGER REFERENCES author`, `book.author` is an `AuthorId` too. Use
  `-- type: book.author INTEGER` to turn that off.
- Conditions such as `EXISTS (…)` and `year > 1990` are a `Bool`, and so is a
  column with `CHECK (is_read IN (0, 1))` if no other value is possible.
- The type is preserved if a value is only passed on, as in `max(id)`, a
  subquery or a view. The result of a calculation has a plain type: `id + 1` is
  an `I64`.
- To choose a type for a single statement, use `-- gives:` or `-- takes:`, with
  a custom type, as in `-- gives: first_day Date?`, or with a plain one such as
  `INTEGER`.
- If a parameter is used with two types, it's an error unless one of them is
  declared with `-- takes:`.

With `-- enum: book.state State`, a type is generated from
`CHECK (state IN ('unread', 'started', 'read'))`, with the constructors
`Unread`, `Started` and `Read` and an instance of `Eq`. It can be declared with
`-- type:` for other columns in which no other strings are allowed.

A value that isn't valid for a type, such as another string in `state`, is an
error when it's read.

In the compiler that's written in Rust, all `data` declarations are read before
`State` is generated, so `data Shelf = { state: State }` is an "unknown type"
there. `State` can still be used in signatures, and as an argument of a type:
with `data Shelf state = { state: state }`, you can use `Shelf State`. Or write
the type by hand, with an instance of `Stored`, and use `-- type:`. The same
limit applies to the types of rows, such as `BooksRow`.

For the reasoning, see [Custom types](decisions/own-types.md).

## Application-defined functions

A function that's written in Cinch can be called from SQL. The arguments and the
result are declared in a file of statements:

```sql
-- function: word_count(body TEXT) INTEGER
-- function: tomorrow(Date) Date?
-- function: joined(sign TEXT, ANY...) TEXT
-- function: checked(TEXT) TEXT or error
-- function: fetched(address TEXT) [IO] TEXT
```

It can then be used in statements, schema files and migrations, like one of
SQLite's own functions. A record type `Functions` is generated by the compiler,
with a field of the declared type for each function, and so is the function
`functions`. Use `add-functions` to add all of them to a connection:

```cinch
add-functions db (functions (Functions { word-count, tomorrow, joined, checked, fetched }))
```

Do that directly after opening the database, and before `migrate`. If a function
is missing on a connection, it's an error when the statement is compiled.

`add-functions` is in `sqlite/extend`, which has to be imported separately,
because it can only be built with the compiler that's written in Rust for now.
For SQL that's assembled at run time, use `sqlite/function` and `sqlite/action`
to create a function without a declaration. For the reasoning, see
[Application-defined functions](decisions/functions-in-cinch.md).

| declaration            | in Cinch                                                                |
| ---------------------- | ----------------------------------------------------------------------- |
| `(TEXT, INTEGER) REAL` | `String -> I64 -> F64`                                                  |
| `(Date) Date?`         | `Date -> Option Date`. The types are those of columns and parameters    |
| `(TEXT, ANY...) TEXT`  | `String -> List Value -> String`. The last argument can be repeated     |
| `(TEXT) TEXT or error` | `String -> Result String String`. An `Err` is an error of the statement |
| `(TEXT) [IO] TEXT`     | `String -> [IO] String`                                                 |
| `() [IO] INTEGER`      | `Unit -> [IO] I64`                                                      |

- An argument can have a name, for documentation only.
- If an argument is `NULL`, the result is `NULL` too, and the function isn't
  called. An argument with a question mark, or with the type `ANY`, can be
  `NULL`.
- The arguments aren't converted by SQLite, so `slug(5)` is an error.
- Only a function without effects can be called in the schema. It always returns
  the same result for the same arguments, which is required for an index and a
  generated column. If the arguments are constants or parameters, it's called
  once in a statement, for any number of rows. A function with `[IO]` can only
  be called in statements.
- The name of a function has to be unique, and can't be that of one of SQLite's
  functions. It isn't case-sensitive.
- `a REGEXP b` is a call of `regexp(b, a)`, a function that isn't part of
  SQLite. With `-- function: regexp(pattern TEXT, text TEXT) Bool`, you can
  define it yourself.

### Table-valued functions

A function with `TABLE` and a list of columns returns rows, and is called in a
`FROM` clause:

```sql
-- function: split(text TEXT, separator TEXT) TABLE (part TEXT)
-- function: related(text TEXT) TABLE (word TEXT, weight REAL)
-- function: lines_of(path TEXT) [IO] TABLE (line TEXT, number INTEGER) or error

-- name: changes
SELECT part, count(*) FROM release, split(changed, ', ') GROUP BY part;
```

| declaration                             | in Cinch                                                                                |
| --------------------------------------- | --------------------------------------------------------------------------------------- |
| `(TEXT, TEXT) TABLE (part TEXT)`        | `String -> String -> List String`                                                       |
| `(TEXT) TABLE (word TEXT, weight REAL)` | `String -> List RelatedRow`. The record has a field for each column                     |
| `(TEXT) [IO] TABLE (…) or error`        | `String -> [IO] Result String (List LinesOfRow)`. An `Err` is an error of the statement |

- An argument can be a column of another table in the `FROM` clause, such as
  `changed` here. The function is then called for each row of that table.
- If an argument is `NULL`, there are no rows, unless it has a question mark or
  the type `ANY`.
- A column can't be `NULL`, unless it has a question mark or the type `ANY`.
- If the order of the rows matters, add a column for it and use `ORDER BY`.
- All rows of a call are in memory at once, even if the statement has a `LIMIT`.
- A function without effects can also be called in a view or a trigger.
- The last argument can't be repeated.

### Aggregates and window functions

Use `-- aggregate:` for a function of all the rows in a group, and `-- window:`
for one that can also remove a row again:

```sql
-- aggregate: median(REAL) REAL?
-- aggregate: weighted(value REAL, weight INTEGER) REAL? or error
-- window: mean(REAL) REAL?
```

The arguments of `sqlite/aggregate` are the initial state, a function that adds
a row to the state, and a function that returns the result for the final state.
In `sqlite/window`, a function that removes a row comes before the last one:

```cinch
mean: Window F64 (Option F64)
mean = sqlite/window (0.0, 0)
  (\(sum, count) one -> (add-f64 sum one, wrapping-add-i64 count 1))
  (\(sum, count) one -> (sub-f64 sum one, wrapping-sub-i64 count 1))
  (\(sum, count) -> if count == 0 then None else Some (div-f64 sum (i64-to-f64 count)))
```

| declaration                                            | in Cinch                                            |
| ------------------------------------------------------ | --------------------------------------------------- |
| `-- aggregate: median(REAL) REAL?`                     | `Aggregate F64 (Option F64)`                        |
| `-- aggregate: weighted(REAL, INTEGER) REAL? or error` | `Aggregate (F64, I64) (Result String (Option F64))` |
| `-- aggregate: count_of() INTEGER`                     | `Aggregate Unit I64`                                |
| `-- window: mean(REAL) REAL?`                          | `Window F64 (Option F64)`                           |

- The state can have any type, which isn't part of the type of the aggregate.
- A row with `NULL` in an argument is skipped, as in SQLite's own aggregates. An
  argument with a question mark, or with the type `ANY`, can be `NULL`.
- For a group without rows, the result is that of the initial state. So it's
  only `NULL` if the result is declared with a question mark.
- The rows are in no particular order, unless there's one in the call, as in
  `streak(day ORDER BY day)`. For that, SQLite 3.44 or later is required.
- Every aggregate can be used with `OVER`, as long as the window only grows or
  is the whole partition. If its start moves, as in `ROWS 6 PRECEDING`, rows
  have to be removed, so the statement is an error if the function is declared
  with `-- aggregate:`.
- An aggregate can have five arguments at most, and no `[IO]`.

### Collations

A collation is an order for strings, and is declared with a name only:

```sql
-- collation: by_number
```

In Cinch, the type is `String -> String -> Ordering`. The collation is used in
the schema and in statements with `COLLATE by_number`, and then applies to
`ORDER BY`, `<`, `=`, `min`, `max`, `DISTINCT`, `GROUP BY`, `UNIQUE` and
indexes.

- Strings for which the result is `EQ` are equal in SQL as well. Only one of
  them can be stored in a `UNIQUE` column, and any of them can be found with
  `WHERE version = '1.9'`.
- It has to be a valid order: if `a` comes before `b`, and `b` before `c`, then
  `a` comes before `c`. Otherwise, rows can be missing in an index.
- Strings that aren't valid UTF-8 come after all others.
- The name can't be `binary`, `nocase` or `rtrim`, which are SQLite's own
  collations, or a word with another meaning in SQL, such as `natural`.
- If a table contains a collation, it's required in every program in which the
  table is used. Without it, the error is `no such collation sequence`.

### Extensions

An extension is a shared library with functions that a program can load into a
connection. It's a module that exports an entry point for SQLite. Everything
else is done in `start`, as in
[examples/helpers/extension.cinch](../examples/helpers/extension.cinch):

```cinch
init connection message api = start connection message api (\_ -> Ok (functions (Functions { by-number, median, split })))

foreign export ccall "sqlite3_helpers_init" init: I64 -> I64 -> I64 -> [IO] I32
```

- The last argument of `start` is a function that returns the functions to add,
  or an `Err` with the reason if the extension can't be loaded. A file can be
  read there first, as in
  [examples/vectors/extension.cinch](../examples/vectors/extension.cinch). The
  connection is passed to this function, for running statements.
- In SQLite, the name `sqlite3_helpers_init` is derived from the name of the
  file: the letters up to the first dot, without a `lib` in front, in lower
  case. Digits and dashes aren't part of it.
- The declarations are in a file of statements as usual. If the extension has no
  tables, there's no schema either:
  `cinch-sqlite words.json --statements functions.sql`.
- Build it with `cinch build extension.cinch --shared`. On macOS, the name of
  the file ends in `.dylib`.
- To load it in the `sqlite3` shell, use `.load ./helpers`. In Python, use
  `db.enable_load_extension(True)`, and then `db.load_extension("./helpers")`.
  Extensions can't be loaded with the SQLite that's part of macOS, and so not in
  a shell or a Python that uses it.
- The SQLite of the program that loads the extension is used. It has to be
  version 3.38 or later. If a shared SQLite is found for the package by the
  linker, it's also listed as a dependency of the library, but none of its
  functions are called.
- The functions have as much stack as a Cinch program, whatever the size of the
  stack in the program that loads the extension.
- The library remains loaded until the program ends, even after its connections
  are closed.
- On Linux, loading a second extension that's written in Cinch fails at the
  moment, with `cannot allocate memory in static TLS block`. Start the program
  with `GLIBC_TUNABLES=glibc.rtld.optional_static_tls=4096` in its environment,
  or put the functions in one extension.

## Number of rows

The number of rows that a statement can return is inferred. The functions that
can be used to run the statement depend on it:

| functions                                            | statement                                                                                                                                                                       |
| ---------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `query-one`                                          | always returns one row: it has an aggregate and no `GROUP BY` or `HAVING`, or no `FROM` and `WHERE`, as in `SELECT EXISTS (…)`, or it's an `INSERT` of one row with `RETURNING` |
| `query-opt`, `query-each`                            | never returns a second row: it's a search by a key, as in `WHERE id = :id`, it has `LIMIT 1`, or it can be used with `query-one`                                                |
| `query`, `query-fold`, `open-cursor`, `query-unique` | any statement with columns                                                                                                                                                      |
| `exec`, `exec-count`, `exec-each`                    | has no columns                                                                                                                                                                  |

A key is the rowid, the primary key, or all columns of a `UNIQUE` constraint or
index. It has to be compared with something that's the same for every row, such
as a parameter or a column of another row that's found by its key. This also
works through joins, views and subqueries. For the reasoning, and for the cases
in which a key isn't enough, see [Number of rows](decisions/how-many-rows.md).

If you know that a statement returns exactly one row, and this isn't inferred,
use `query-unique`, which fails otherwise. If any of several rows is fine, add
`LIMIT 1`.

## Names in Cinch

| in the files                      | in Cinch                                                                                                                                                       |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `-- name: books-by`               | `books-by`, with the types `BooksByParams` and `BooksByRow` if there are several parameters or columns                                                         |
| `-- row: person`                  | `PersonRow` for the rows                                                                                                                                       |
| `-- table: person`                | `PersonRow`, `PersonNew` for `insert`, `PersonChange` for `update`, `person-table`, `person-unchanged`, and `PersonKey` if the primary key has several columns |
| `-- enum: … State`                | `State`, with a constructor for each string: `on shelf` is `OnShelf`                                                                                           |
| `-- function: word_count(…)`      | the field `word-count` of the record `Functions`. Use `functions` to convert this record to the argument of `add-functions`                                    |
| `-- function: split(…) TABLE (…)` | the same, and `SplitRow` if the rows have several columns                                                                                                      |
| the schema                        | `schema`, a string with the contents of the schema files                                                                                                       |

- `is_read` and `isRead` are the field `is-read`, and the types for `pet_owner`
  are `PetOwnerRow` and so on.
- `-col` is added to a name that's reserved in Cinch: `where` is `where-col`.
- In Cinch, there can't be a digit after a dash, so `line_2` is `line2`.
- If two columns of a table would be the same field, the position in the table
  is added to the later one, as in `name-c3`.
- The name of the type is put in front of a constructor that would start with a
  digit, shadow something such as `Some`, or have the same name as another
  constructor or record: `1st` is `State1st`. If two strings of a type would
  still be the same, their positions in the list are added too: `C++` is
  `StateC2`.

It's an error if two statements or tables would have the same names in Cinch.

## Not supported

- Attached databases. Only the tables of your schema are known.
