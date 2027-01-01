# Guarantees

This page is a list of what's checked when a program is built, what's checked at
run time, and what isn't checked. It only applies to this library. Cinch itself
is young, and any of these guarantees can be broken by a bug in the compiler.

## Checked by the compiler

For each of these mistakes, there's a program in [tests/refuse](../tests/refuse)
that must fail to compile, for the reason in its second line.

- A connection is closed exactly once on every path, including those on which
  something fails.
- A connection can't be used after it's closed. It can't be closed while it's
  borrowed by an open cursor, a function or a statement.
- A cursor is read to its end or closed.
- A row, and a view of a string or a blob in it, can't be used outside the
  function that reads the row, because the memory is freed at the next step.
- Statements that write, scripts and transactions for writing can't be run on a
  read-only connection.
- A connection can't be used by two tasks, whether it's moved or borrowed. A
  cursor can't be moved to another task. At the moment, a task that calls C is
  rejected by the compiler, so a connection can't be used in a task at all.
- The input and the output of a statement have the types that are declared in
  its type.
- `exec` is only for statements without rows.
- A `Result` can't be dropped by accident. Use `ignore` to drop it on purpose.

For the statements and tables of a snapshot:

- All parameters of a statement have to be passed, with the right types. Only
  the columns that the statement returns can be used, and `NULL` has to be
  handled if a column can be `NULL`.
- The ID of an author can't be used in place of the ID of a book, if
  [custom types](sql-support.md#custom-types) are declared for the columns. An
  instance of `Stored` for the right storage class is required. A `case` on a
  type from a `CHECK` constraint has to cover all its strings.
- `query-one` is only for statements that always return one row, and `query-opt`
  and `query-each` for those that never return more than one.
- A function is required for each `-- function:`, `-- aggregate:`, `-- window:`
  and `-- collation:` in the files, with the declared types and effects. The
  rows of a table-valued function have the declared columns. A window function
  requires a function that removes a row.
- In a new row of a table, a value is required for every column, including those
  that can be `NULL`, unless the column has a default or is the rowid. Generated
  columns can't be set. `find`, `update` and `delete` can only be used with a
  table that has a primary key.
- A module that imports `sqlite/reflect` has to declare a snapshot, in the
  format of this version of the library.

## Checked by `cinch-sqlite`

Each statement is compiled by SQLite with the schema from your files. So a wrong
table, column or function is an error, and so is a row with too few values. In
SQLite, the content of a view or a trigger is only checked when it's used. So a
query of each view, and an `INSERT`, an `UPDATE` and a `DELETE` for each table,
are compiled as well. Foreign keys that don't match are also found this way.

A type is only inferred for a column if no other type is possible there. This
depends on four things: no other type can be stored in a `STRICT` table, rows
that violate a `CHECK` constraint are rejected, the results of SQLite's
functions are as listed in the checker, and statements and constraints are
interpreted in the same way as in SQLite. The last two are tested with every
function, with random statements and with 3,300 constraints, but not proved. You
have to declare the type of all other columns, and it's checked that this type
is possible.

The number of rows is inferred on the same basis, and from the keys of the
tables. If a second row can't be ruled out, the type of the statement is the one
for any number of rows.

A type from `-- type:` has to match what's guaranteed by SQLite, and it has no
influence on `NULL` or on the number of rows. If nothing is guaranteed for the
column, you have to declare the storage class as well.

The arguments of an
[application-defined function](sql-support.md#application-defined-functions)
have to match the declared types. These functions aren't available in the
checker. If one is called in the schema or in a migration, it's replaced by a
stand-in, which returns a made-up value of the right type, or two rows of
made-up values for a table-valued function. An aggregate without a function that
removes a row can't be used with a window whose start moves, even if that's in a
view or a trigger used by a statement.

The type of a parameter is a guess at what you mean, because any value is
accepted by SQLite almost everywhere. If you declare another type, it has to
match the columns in which the parameter is stored or with which it's compared.

The migrations are run on an empty database, and the SQL of the result has to be
the same as in the schema files, apart from comments, white space, and the case
and quotes of names. A change to a migration that's in an earlier snapshot is an
error, unless it's the last one there. Each new migration is also run on tables
with rows, but these are only samples. With other rows, a migration can still
fail or lose data.

## Checked at run time

- **Every value that's read,** including those of checked statements. An
  `INTEGER` can't be read as a string or the other way round, `nullable` is
  required for `NULL`, and a string has to be valid UTF-8. An `INTEGER` can only
  be read with `real` if it's from -2^53 to 2^53, because all of these can be
  represented exactly as an `F64`. In SQLite itself, each of these would be
  converted without an error.
- **Values of custom types.** A string that isn't in the list of the `CHECK`
  constraint, or a value for which `from-stored` returns `None`, is an error
  with the name of the column.
- **The number of values and the names of parameters.** In SQLite, a missing
  value is `NULL`.
- **NaN.** It would be `NULL` in SQLite as well, so a call with NaN as a
  parameter fails, and so does a call of an application-defined function that
  returns it.
- **The arguments of application-defined functions.** Any value can be passed to
  them, for example in a `dynamic` statement. A value of another type is an
  error, with the name of the function and the position of the argument.
- **The version of SQLite that loads an extension.** The extension isn't loaded
  with a version before 3.38.
- **The number of rows,** in the functions for one row. With `query-one`,
  `query-opt`, `query-each` and `query-unique`, it's an error if there's a
  second row. That's possible if a key of the snapshot is missing in the
  database, or if the statement is a `dynamic` one.
- **The columns of a statement that returns rows,** if they're named, as in
  checked statements. Their names are compared before the first run on a
  connection, and after a table has changed, before the next row is read. If
  they're different, every call fails, so the values of a `SELECT *` can't end
  up in the wrong fields. Two statements with the same SQL are
  [an exception](#not-checked).
- **The SQL of a statement.** It has to be exactly one statement, without a zero
  byte.
- **Writing on a read-only connection.** What a `dynamic` statement does isn't
  known at compile time. The database is opened read-only, so a statement that
  writes fails.
- **Symbolic links,** if a file is opened with `no-links`. A symbolic link
  anywhere in the path is then an error.
- **Transactions.** If the body fails, its changes are rolled back. After some
  errors, such as a full disk, the complete transaction is rolled back by
  SQLite. From then on, every statement in the body fails, so none of its
  changes can remain.
- **The schema of a database,** if `migrate` is called, or if `pending` returns
  no names. The tables, columns, keys, references and indexes have to be those
  of the snapshot, and its views and triggers have to exist. Additional tables,
  views, indexes and triggers aren't an error.
- **Migrations.** Either all missing migrations are run, or none. It's an error
  if the migrations that were run on a database differ from those of this
  program, or if there are more of them than in this program.
- **Committing the changes of a statement.** In SQLite, errors in committing are
  only reported when a statement ends, so it's run to the end in every function.
  Use `close-cursor` to end a statement that still has rows.

## Not checked

- Whether a snapshot is up to date. Only the JSON file is read by the compiler,
  and not the SQL files. Run `cinch-sqlite` with `--check` in CI.
- Whether the schema of the database is that of the snapshot, if neither
  `migrate` nor `pending` is called. If a table or a column is missing, the
  statements that use it fail at run time. Rows with other types fail when
  they're read.
- Which `CHECK` constraints there are in the database, the collations of its
  columns, the expressions of generated columns and defaults, and the content of
  its views and triggers. They aren't compared in `migrate`. With
  `cinch-sqlite --try`, the tokens of their SQL are compared. With
  `PRAGMA ignore_check_constraints`, there can also be rows that violate a
  constraint. Reading such a row fails if a value has another type than the
  constraint allows, or if it's a second row.
- Whether the application-defined functions and collations were added to a
  connection. A missing one is an error when a statement is compiled, including
  a statement that writes to a table with an index on the function.
- Whether an index or a stored column contains the current results of a
  function. After changing a function or a collation that's used in the schema,
  run `REINDEX`, and update the rows of a table in which the results of the
  function are stored.
- Whether a collation is a valid order. If `a` comes before `b`, `b` before `c`,
  and `c` before `a`, rows can be missed in an index.
- Whether the two functions of a window function match, so that exactly what was
  added is removed. If they don't, the results are wrong for a window whose
  start moves.
- Whether an extension can crash. If one of its functions runs out of memory or
  stack, or is stopped by an error in Cinch's runtime, the program that has
  loaded it ends too.
- The type in `-- takes:` for a parameter that isn't stored in a column or
  compared with one. In SQLite, a value of the wrong type is only an error if
  it's stored in a `STRICT` table.
- The type in `-- gives:` for a column, until a row with another type is read.
- Whether the functions of a `Stored` instance match. If `to-stored` returns
  another value than the one that was read, the row isn't found by it in SQL. An
  example is a time that was written with `subsec` in SQLite, because
  `10:30:00.000` and `10:30:00` are the same `DateTime`.
- The SQL of a `dynamic` statement. A wrong column or table is an error at run
  time.
- The columns of a statement, if another one with the same SQL and other names
  is run on the same connection. Once the names of one of them are found to be
  right, those of the other aren't compared, and its values can end up in the
  wrong fields. That's only possible if you write the names yourself, or use the
  statements of two snapshots with one connection.
- Whether the bytes of a `Utf8`, or of a parameter with the type `UTF8`, are
  valid UTF-8. If they aren't, reading them as a string fails.
- How the address from `raw` is used. It's for calls that are missing in the
  library. It isn't valid any more after the connection is closed, and in
  another task, only `sqlite3_interrupt` can be called with it.
- Whether an application-defined function uses another connection that was only
  borrowed. The function can be called until its own connection is closed, also
  in a task to which that one was moved. By then, the borrowed one could be
  closed or in use.
- Whether a statement has changed anything if its call fails while a row is
  read, or with `SeveralRows`. With `RETURNING`, all changes are made before the
  first row is returned. In a `transaction`, they're rolled back.
- `BEGIN`, `COMMIT` and `ROLLBACK` in a script or a dynamic statement. Use
  `transaction`, `read-transaction` and `savepoint`.
- The name in a `pragma`. Unknown names are ignored by SQLite.
- Which functions use a database. In Cinch's effects, there's no difference
  between a database and other input and output: all of it is `[IO]`.
