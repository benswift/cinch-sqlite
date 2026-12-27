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

| comment        | what it says                                                                                                                                   |
| -------------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| `-- name:`     | the statement's name in Cinch: small letters, digits and dashes                                                                                |
| `-- takes:`    | what parameters hold. One parameter needs no name: `-- takes: INTEGER`                                                                         |
| `-- gives:`    | what columns hold, in the same way                                                                                                             |
| `-- row:`      | the name of its rows. Statements with the same `-- row:` and columns share a type                                                              |
| `-- table:`    | tables whose types you want, as in `-- table: person, pet`. It stands by itself and belongs to no statement                                    |
| `-- type:`     | what a column of a table holds, as in `-- type: person.id PersonId`. It stands by itself and holds for all files                               |
| `-- enum:`     | a type to make from the texts that a column can hold, as in `-- enum: person.state State`                                                      |
| `-- function:` | a function that's written in Cinch, as in `-- function: slug(TEXT) TEXT`. It stands by itself and holds for all files, those of the schema too |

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

With a question mark it can be NULL: `INTEGER?` is an `Option I64`. Any other
name that looks like a type in Cinch is
[one of the program's](#types-of-the-program).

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
| from a table that isn't `STRICT`, or a virtual table                           | it could hold anything that its `CHECK`s let in. `-- type:` says it once for all statements                        |
| a value from JSON, as in `json_extract(…)`                                     | it can be an INTEGER, a REAL or a TEXT                                                                             |
| a number that's read from text, as in `name + 1`                               | it can be an INTEGER or a REAL. A `CAST` says which                                                                |
| a function that's newer than the tool, or one such as `fts5_locale(…)`         | the tool doesn't know what it gives                                                                                |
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
| follows `LIMIT` or `OFFSET`                                                              | `INTEGER`                                                                        |
| is a condition, as in `WHERE :all OR year > 1990`                                        | `Bool`                                                                           |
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

## Types of the program

`-- type: author.id AuthorId` makes an `AuthorId` of every `author.id`: in the
rows of the table, in what a statement gives, and for a parameter that's stored
there or compared with it. The program needs an instance that says what SQLite
holds for the type. One that wraps an `I64`, an `F64`, a `String`, a `Bytes` or
a `Value` can derive that:

```cinch
data AuthorId
  | AuthorId I64
  deriving (Stored)
```

For any other type, write the two functions. Here SQLite holds a date as a
number of days:

```cinch
-- | A date that SQLite has as the number of days since 1970.
data Day
  | Day Date

instance Stored Day I64
  to-stored (Day one) = date/to-epoch-days one
  from-stored days = option/map (\one -> Day one) (date/from-epoch-days days)
```

The module with the `snapshot` has to define or import the types that the files
name. The library has three of them already:

| type       | SQLite holds                                                                                                      |
| ---------- | ----------------------------------------------------------------------------------------------------------------- |
| `Bool`     | the INTEGER 0 or 1                                                                                                |
| `Date`     | a TEXT such as `2026-12-27`, as `date()` gives it. It's Cinch's `data/time/date`                                  |
| `DateTime` | a TEXT such as `2026-12-27 10:30:00`, as `datetime()` and `CURRENT_TIMESTAMP` give it. It's `data/time/date-time` |

If SQLite doesn't make sure of what a column holds, say that too, as in
`-- type: visit.reader INTEGER AS AuthorId`. The three above don't need it.

These rules decide what has a type of the program:

- A foreign key passes the type on. With `author INTEGER REFERENCES author`, the
  column `book.author` is an `AuthorId` too. `-- type: book.author INTEGER`
  turns that off.
- Conditions such as `EXISTS (…)` and `year > 1990` are a `Bool`, and so is a
  column with `CHECK (is_read IN (0, 1))` that can't hold anything else.
- A type stays with a value that's only passed on, as in `max(id)`, a subquery
  or a view. A calculation gives a plain value: `id + 1` is an `I64`.
- `-- gives:` and `-- takes:` can name a type for one statement, as in
  `-- gives: first_day Date?`, or ask for the plain one with `INTEGER`.
- A parameter that's used with two types is an error, until `-- takes:` says
  which one it is.

`-- enum: book.state State` makes a type from
`CHECK (state IN ('unread', 'started', 'read'))`, with the constructors
`Unread`, `Started` and `Read` and an instance of `Eq`. `-- type:` can give it
to other columns that hold no other texts.

A value that the type doesn't have, such as another text in `state`, is an error
when it's read.

The compiler that's written in Rust reads every `data` declaration before it
makes `State`, so `data Shelf = { state: State }` is an "unknown type" there.
Signatures can name `State`, and so can an argument of a type: with
`data Shelf state = { state: state }`, a `Shelf State` works. Or write the type
by hand, with an instance of `Stored`, and use `-- type:`. The types of rows,
such as `BooksRow`, have the same limit.

[A program's own types](decisions/own-types.md) has the reasoning.

## Functions of the program

A line in a file of statements says that the program has a function for SQL to
call, and what that takes and gives:

```sql
-- function: word_count(body TEXT) INTEGER
-- function: tomorrow(Date) Date?
-- function: joined(sign TEXT, ANY...) TEXT
-- function: checked(TEXT) TEXT or error
-- function: fetched(address TEXT) [IO] TEXT
```

Statements, schema files and migrations can then use it like one of SQLite's.
The compiler makes a record `Functions`, which has a field for each of these
with the type that the line says, and a function `functions`. `add-functions`
gives them to a connection:

```cinch
add-functions db (functions (Functions { word-count, tomorrow, joined, checked, fetched }))
```

Do that right after opening, and before `migrate`. SQLite reports a function
that a connection lacks when it compiles the statement.

`add-functions` is in `sqlite/extend`, and a program imports that by itself,
because only the compiler that's written in Rust can build it for now. For SQL
that's put together at run time, `sqlite/function` and `sqlite/action` make a
function without a declaration.
[Functions in Cinch](decisions/functions-in-cinch.md) has the reasoning.

| in the line            | in Cinch                                                                |
| ---------------------- | ----------------------------------------------------------------------- |
| `(TEXT, INTEGER) REAL` | `String -> I64 -> F64`                                                  |
| `(Date) Date?`         | `Date -> Option Date`. The types are those of columns and parameters    |
| `(TEXT, ANY...) TEXT`  | `String -> List Value -> String`. The last argument can be repeated     |
| `(TEXT) TEXT or error` | `String -> Result String String`. An `Err` is an error of the statement |
| `(TEXT) [IO] TEXT`     | `String -> [IO] String`                                                 |
| `() [IO] INTEGER`      | `Unit -> [IO] I64`                                                      |

- An argument can have a name, which only says what it's for.
- If an argument is NULL, so is the result, and the function isn't called. An
  argument with a question mark, or one that's `ANY`, can be NULL.
- SQLite doesn't convert the arguments, so `slug(5)` is an error.
- The schema can only call a function without effects. Such a function always
  gives the same for the same arguments, which an index and a generated column
  need. If the arguments are constants or parameters, a statement calls it once,
  whatever the number of rows. One with `[IO]` is for statements alone.
- A name stands for one function. It can't be one that SQLite has, and it
  doesn't tell small letters from capitals.
- `a REGEXP b` calls `regexp(b, a)`, which SQLite doesn't have. With
  `-- function: regexp(pattern TEXT, text TEXT) Bool` the program provides it.

### Functions that give rows

With `TABLE` and some columns, a function gives rows, and SQL calls it in a
`FROM`:

```sql
-- function: split(text TEXT, separator TEXT) TABLE (part TEXT)
-- function: related(text TEXT) TABLE (word TEXT, weight REAL)
-- function: lines_of(path TEXT) [IO] TABLE (line TEXT, number INTEGER) or error

-- name: changes
SELECT part, count(*) FROM release, split(changed, ', ') GROUP BY part;
```

| in the line                             | in Cinch                                                                                |
| --------------------------------------- | --------------------------------------------------------------------------------------- |
| `(TEXT, TEXT) TABLE (part TEXT)`        | `String -> String -> List String`                                                       |
| `(TEXT) TABLE (word TEXT, weight REAL)` | `String -> List RelatedRow`. The record has a field for each column                     |
| `(TEXT) [IO] TABLE (…) or error`        | `String -> [IO] Result String (List LinesOfRow)`. An `Err` is an error of the statement |

- An argument can come from another table of the `FROM`, as `changed` does here.
  SQLite then calls the function for each row of that table.
- If an argument is NULL, there are no rows, unless it has a question mark or is
  `ANY`.
- A column has no NULL, unless it has a question mark or is `ANY`.
- To rely on the order of the rows, give them a column for it and use
  `ORDER BY`.
- All rows of a call are in memory at once, even if the statement has a `LIMIT`.
- A view and a trigger can call one that has no effects. The last argument can't
  be repeated.

### Aggregates and window functions

`-- aggregate:` is for a function of all the rows in a group. `-- window:` is
for one that can also take a row back:

```sql
-- aggregate: median(REAL) REAL?
-- aggregate: weighted(value REAL, weight INTEGER) REAL? or error
-- window: mean(REAL) REAL?
```

`sqlite/aggregate` makes one from the state that it starts with, a function that
adds a row to the state, and one that makes the result from the last state. In
`sqlite/window`, a function that takes a row back comes before the result:

```cinch
mean: Window F64 (Option F64)
mean = sqlite/window (0.0, 0)
  (\(sum, count) one -> (add-f64 sum one, wrapping-add-i64 count 1))
  (\(sum, count) one -> (sub-f64 sum one, wrapping-sub-i64 count 1))
  (\(sum, count) -> if count == 0 then None else Some (div-f64 sum (i64-to-f64 count)))
```

| in the line                                            | in Cinch                                            |
| ------------------------------------------------------ | --------------------------------------------------- |
| `-- aggregate: median(REAL) REAL?`                     | `Aggregate F64 (Option F64)`                        |
| `-- aggregate: weighted(REAL, INTEGER) REAL? or error` | `Aggregate (F64, I64) (Result String (Option F64))` |
| `-- aggregate: count_of() INTEGER`                     | `Aggregate Unit I64`                                |
| `-- window: mean(REAL) REAL?`                          | `Window F64 (Option F64)`                           |

- The state can have any type. It isn't part of the aggregate's type.
- A row with a NULL in an argument is left out, as SQLite's own aggregates do.
  An argument with a question mark, or one that's `ANY`, can be NULL.
- A group without rows gives what the first state gives. So the result is only
  NULL if the line has a question mark.
- The rows come in any order, unless the call has one, as in
  `streak(day ORDER BY day)`. SQLite has that since 3.44.
- Every aggregate works with `OVER`, as long as the window only grows or is the
  whole partition. If its start moves, as in `ROWS 6 PRECEDING`, SQLite takes
  rows back, and the tool reports the statement if the function is declared with
  `-- aggregate:`.
- An aggregate can have five arguments at most, and no `[IO]`.

### Collations

`-- collation:` is for an order of texts, and only needs a name:

```sql
-- collation: by_number
```

In Cinch that's a `String -> String -> Ordering`. The schema and statements use
it with `COLLATE by_number`, and it then decides about `ORDER BY`, `<`, `=`,
`min`, `max`, `DISTINCT`, `GROUP BY`, `UNIQUE` and indexes.

- Texts for which it gives `EQ` are equal in SQL as well. A `UNIQUE` column only
  takes one of them, and `WHERE version = '1.9'` finds any of them.
- It has to be an order: if `a` comes before `b`, and `b` before `c`, then `a`
  comes before `c`. With one that isn't, an index can lack rows.
- Texts that aren't UTF-8 come after all others.
- The name can't be one of SQLite's, which are `binary`, `nocase` and `rtrim`,
  or a word such as `natural`, for which SQL has another use.
- Any program that uses the table needs the collation. Without it, SQLite
  reports `no such collation sequence`.

### Extensions

An extension is a shared library with functions, which a program loads into a
connection. It's a module that exports a function for SQLite to call, and
`start` does the rest, as in
[examples/helpers/extension.cinch](../examples/helpers/extension.cinch):

```cinch
init connection message api = start connection message api (\_ -> Ok (functions (Functions { by-number, median, split })))

foreign export ccall "sqlite3_helpers_init" init: I64 -> I64 -> I64 -> [IO] I32
```

- The last argument of `start` gives the functions, or an `Err` with a message
  that says why the extension can't be loaded. It can read a file first, as
  [examples/vectors/extension.cinch](../examples/vectors/extension.cinch) does.
  It also gets the connection, to run statements on.
- SQLite makes the name `sqlite3_helpers_init` from that of the file. It takes
  the letters up to the first dot, without a `lib` in front, and makes them
  small. A digit or a dash isn't part of it.
- The declarations are in a file of statements as usual. If the extension has no
  tables, there's no schema either:
  `cinch-sqlite words.json --statements functions.sql`.
- Build it with `cinch build extension.cinch --shared`. On macOS the file's name
  ends in `.dylib`.
- In the `sqlite3` shell, `.load ./helpers` loads it. In Python,
  `db.enable_load_extension(True)` allows that, and
  `db.load_extension("./helpers")` does it. The SQLite that comes with macOS
  can't load extensions, and neither can the shell and the Python that use it.
- It uses the SQLite of the program that loads it, which has to be version 3.38
  or later. If the linker finds a shared SQLite for the package, the library
  also lists that as one that it needs, but calls nothing in it.
- Its functions have as much stack as a Cinch program, whatever the program that
  loads it has.
- The library stays loaded until the program ends, also after its connections
  are closed.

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

| in the files                      | in Cinch                                                                                                                                                       |
| --------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `-- name: books-by`               | `books-by`, with the types `BooksByParams` and `BooksByRow` if it has several parameters or columns                                                            |
| `-- row: person`                  | `PersonRow` for the rows                                                                                                                                       |
| `-- table: person`                | `PersonRow`, `PersonNew` for `insert`, `PersonChange` for `update`, `person-table`, `person-unchanged`, and `PersonKey` if the primary key has several columns |
| `-- enum: … State`                | `State`, with a constructor for each text: `on shelf` is `OnShelf`                                                                                             |
| `-- function: word_count(…)`      | the field `word-count` of the record `Functions`, which `functions` turns into what `add-functions` takes                                                      |
| `-- function: split(…) TABLE (…)` | the same, and `SplitRow` if its rows have several columns                                                                                                      |
| the schema                        | `schema`, the text of the schema files                                                                                                                         |

- `is_read` and `isRead` are the field `is-read`, and `pet_owner` begins the
  types `PetOwnerRow` and so on.
- A name that Cinch reserves gets `-col` after it: `where` is `where-col`.
- Cinch has no digit after a dash, so `line_2` is `line2`.
- If two columns of a table would be the same field, the later one gets its
  place in the table as well, as in `name-c3`.
- A constructor gets the name of its type in front if it would begin with a
  digit, hide something such as `Some`, or have the name of another constructor
  or record. `1st` is `State1st`. If two texts of a type would still be the
  same, they get their places in the list as well: `C++` is `StateC2`.

Two statements or tables can't have the same names in Cinch. The tool reports
it.

## Not supported

- Attached databases. The tool knows only the tables of your schema.
