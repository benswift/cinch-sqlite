# What the types guarantee

This page says what is checked when a program is built, what is checked when it
runs, and what nothing checks. It's about this library. Cinch itself is young,
and a fault in the compiler can break any of it.

## What the compiler checks

Each of these mistakes has a program in [tests/refuse](../tests/refuse) that
must fail to compile, for the reason that its second line gives.

- A connection is closed exactly once on every path, including those on which
  something fails.
- Nothing uses a connection after it's closed. It can't be closed while a cursor
  is open on it, or while there's a function or a statement that uses it.
- A cursor is read to its end or closed.
- A row, and a view of a text or a blob in it, can't leave the function that
  reads the row. SQLite frees that memory at the next step.
- A connection for reading takes no statement that writes, no script and no
  transaction for writing.
- Two tasks can't use one connection, whether it's given away or lent. A cursor
  stays in its task.
- A statement takes the type of input that it says, and gives the type of output
  that it says.
- `exec` only takes a statement without rows.
- A `Result` can't be dropped by accident. `ignore` drops it on purpose.

And for the statements and tables of a snapshot:

- A call gives every parameter of a statement, with its type. A program can only
  use the columns that the statement gives, and has to deal with those that can
  be NULL.
- The number of an author doesn't go where that of a book is needed, if the
  files give the columns
  [types of the program](sql-support.md#types-of-the-program). There has to be
  an instance of `Stored` that fits what SQLite holds. A `case` on a type from a
  `CHECK` has to cover all its texts.
- `query-one` only takes a statement that always gives one row, and `query-opt`
  and `query-each` one that never gives more.
- A program has a function for each `-- function:`, `-- aggregate:`,
  `-- window:` and `-- collation:` of its files, with the types and effects that
  the line says. The rows of a function have the columns that its line says. A
  window function has a way to take a row back.
- A new row of a table has every column for which SQLite has no value of its
  own, and can't have one that SQLite computes. Only a table with a primary key
  has `find`, `update` and `delete`.
- A module that imports `sqlite/reflect` has a snapshot, in the format that this
  version reads.

## What the tool checks

`cinch-sqlite` lets SQLite compile each statement with the schema from your
files. So a wrong table, column or function is an error there, and so is a row
with too few values. SQLite only looks at what's in a view or a trigger when
something uses it. So the tool also compiles a query of each view, and an
`INSERT`, an `UPDATE` and a `DELETE` for each table. That finds foreign keys
that don't fit too.

It gives a column a type only if SQLite can give no other there. That rests on
four things: SQLite stores nothing else in a STRICT table, it keeps out what a
`CHECK` constraint forbids, its functions give what the tool's table says, and
the tool reads statements and constraints as SQLite does. The last two are
tested with every function, with random statements and with 3,300 constraints,
and not proved. You have to write down the type of the other columns, and the
tool checks that it's possible there.

How many rows a statement gives rests on the same, and on the keys of the
tables. If those don't show that there's never a second row, the type says that
there can be any number.

A type from `-- type:` has to agree with what SQLite makes sure of, and doesn't
change what the tool says of NULL or of the number of rows. If SQLite makes sure
of nothing there, you have to write down what it holds.

The arguments of a [function in Cinch](sql-support.md#functions-of-the-program)
have to be of the types that its line says. The tool can't call it. Where SQLite
runs the schema or a migration, it calls a stand-in that makes up a value of the
right type, or two rows of them. An aggregate that can't take a row back can't
be in a window whose start moves, also if that's in a view or a trigger that a
statement uses.

The type of a parameter is a guess at what you mean, because SQLite takes any
value almost everywhere. If you write down another one, it has to suit the
columns that the parameter is stored in or compared with.

It runs the migrations on an empty database, and what they make has to have the
same SQL as the schema files, apart from comments, spaces, and the case and
quotes of names. It rejects a change to a migration that an earlier snapshot
has, unless it's the last one there. It runs each new migration on tables with
rows as well, but those are only samples. A migration can still fail, or lose
something, in a database that has others.

## What is checked when a program runs

- **Every value that's read,** also those of checked statements. An INTEGER
  isn't read as text or the other way round, a NULL needs `nullable`, and a text
  has to be valid UTF-8. `real` takes an INTEGER if it's a number that an `F64`
  holds exactly. SQLite would convert each of these without a word.
- **That a value is one of its type's.** A text that isn't in the list of the
  `CHECK`, or something that `from-stored` gives `None` for, is an error with
  the name of the column.
- **The number of values and the names of parameters.** SQLite takes a missing
  one to be NULL.
- **NaN.** SQLite takes that to be NULL too, so a call that passes one fails,
  and so does a function in Cinch that gives one.
- **The arguments of a function in Cinch.** SQLite passes it any value, for
  example from a `dynamic` statement. One of another type is an error, with the
  name of the function and the number of the argument.
- **The version of SQLite that loads an extension.** With one before 3.38, the
  extension isn't loaded.
- **The number of rows,** by the functions that give one. `query-one`,
  `query-opt`, `query-each` and `query-unique` look for a second row, and fail
  if there is one. It can be there if the database lacks a key of the snapshot,
  or if the statement is a `dynamic` one.
- **The columns of a statement that names them,** as checked statements do,
  once, when it's compiled. So a `SELECT *` fails if the table has changed, and
  doesn't put values in the wrong fields.
- **The text of a statement.** It has to be exactly one statement, and can't
  have a zero byte in it.
- **Writing with a connection for reading.** The compiler doesn't know what the
  text of a `dynamic` statement does. SQLite opens the database for reading
  only, so one that writes fails.
- **Symbolic links,** if the program opens a file with `no-links`. One anywhere
  in the path is an error then.
- **Transactions.** If the body fails, its changes are undone. After some
  errors, such as a full disk, SQLite undoes a whole transaction by itself. From
  then on every statement in the body fails, so none of its changes can stay
  behind.
- **The schema of a database,** when the program calls `migrate`, or `pending`
  gives no names. The tables, columns, keys, references and indexes have to be
  those of the snapshot, and its views and triggers have to be there. Other
  tables, views, indexes and triggers are no error.
- **Migrations.** All that a database lacks run, or none. A database that has
  run other ones than this program's, or more of them, is an error.
- **That what a statement wrote is committed.** SQLite only says so when the
  statement ends, so each function goes on to that. `close-cursor` ends one that
  still has rows.

## What nothing checks

- That a snapshot is up to date. The compiler reads the JSON file and doesn't
  look at the SQL files. Run `cinch-sqlite` with `--check` in CI.
- That the database has the schema of the snapshot, if the program doesn't call
  `migrate` or `pending`. If a table or a column is missing, the statements that
  use it fail when they run. Rows of another type fail when they're read.
- Which CHECK constraints the database has, how it sorts the text of a column,
  how it computes a generated column or a default, and what its views and
  triggers do. `migrate` doesn't compare them. `cinch-sqlite --try` compares the
  words of their SQL. A row can also get past a constraint with
  `PRAGMA ignore_check_constraints`. Reading one fails if a value has another
  type than the constraint allows, or if it's a second row.
- That a connection has the program's functions and collations. SQLite reports
  one that's missing when it compiles a statement. That can also be a statement
  that writes to a table with an index on the function.
- That an index or a stored column has what a function gives now. If you change
  a function or a collation that the schema uses, run `REINDEX`, and update the
  rows of a table that stores the function's results.
- That a collation is an order. If it says that `a` comes before `b`, `b` before
  `c`, and `c` before `a`, SQLite can miss rows in an index.
- That a window function takes back what it has added. If its two functions
  don't fit together, a window that moves gives wrong results.
- That an extension leaves the program that loads it running. If its functions
  run out of memory or of stack, or a fault in Cinch's runtime stops them, that
  program ends too.
- What `-- takes:` says of a parameter that isn't stored in a column or compared
  with one. SQLite reports a value of the wrong type only when it's stored in a
  STRICT table.
- What `-- gives:` says of a column, until a row is read that has something
  else.
- That the functions of an instance of `Stored` fit together. If `to-stored`
  gives something else for a value than what it was read from, SQL doesn't find
  the row by it. The times that SQLite writes with `subsec` are such a case,
  because `10:30:00.000` and `10:30:00` are the same `DateTime`.
- What the SQL of a `dynamic` statement does. A wrong column or table fails when
  it runs.
- Whether the bytes of a `Utf8`, or of a parameter with the type `UTF8`, are
  text. Reading them back as text fails if they aren't.
- What a program does with the address that `raw` gives. It's for calls that the
  library lacks.
- That a statement changed nothing if its call fails while reading a row, or
  with `SeveralRows`. With `RETURNING`, SQLite makes all the changes before it
  gives the first row. In a `transaction` they're undone.
- `BEGIN`, `COMMIT` and `ROLLBACK` in a script or a dynamic statement. Use
  `transaction`, `read-transaction` and `savepoint`.
- The name in a `pragma`. SQLite ignores one that it doesn't know.
- Which functions use a database. Cinch's effects don't tell that from other
  input and output, and all of it is `[IO]`.
