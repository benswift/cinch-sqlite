# What the types guarantee

This page says what the compiler checks, what is checked when a program runs,
and what nothing checks. It's about this library. Cinch itself is young, and a
fault in the compiler can break any of it.

## What the compiler checks

Each of these mistakes has a program in [tests/refuse](../tests/refuse) that must
fail to compile, for the reason that its second line gives.

- A connection is closed exactly once on every path, including those on which
  something fails.
- Nothing uses a connection after it's closed, and it can't be closed while a
  cursor is open on it.
- A cursor is read to its end or closed.
- A row, and a view of a text or a blob in it, can't leave the function that
  reads the row. SQLite frees that memory at the next step.
- A connection for reading takes no `Statement ReadWrite`, no script and no
  transaction for writing.
- Two tasks can't use one connection, whether it's given away or lent.
- A statement takes the type of input that it says, and gives the type of output
  that it says.
- A `Result` can't be dropped by accident. `ignore` drops it on purpose.

## What is checked when a program runs

- **Every value that's read.** An INTEGER isn't read as text or the other way
  round, a NULL needs `nullable`, and a text has to be valid UTF-8. `real` takes
  an INTEGER if it's a number that an `F64` holds exactly. SQLite would convert
  each of these without a word.
- **The number of values and the names of parameters.** SQLite takes a missing
  one to be NULL.
- **The columns of a statement that names them**, once, when it's compiled. So a
  `SELECT *` fails if the table has changed, and doesn't put values in the wrong
  fields.
- **The text of a statement.** It has to be exactly one statement, and can't
  have a zero byte in it.
- **Writing with a connection for reading.** The compiler doesn't know what the
  text of a `dynamic` statement does. SQLite opens the database for reading only,
  so one that writes fails.
- **Transactions.** If the body fails, its changes are undone. After some errors,
  such as a full disk, SQLite undoes a whole transaction by itself. From then on
  every statement in the body fails, so none of its changes can stay behind.

## What nothing checks

- `raw` gives the address of a connection, for calls that the library lacks. What
  a program does with it is up to the program.
- `dynamic` takes the program's word for what its SQL does. A wrong column or
  table fails when it runs.
- `Utf8` stores bytes as text without looking at them. Reading them back as
  text fails if they aren't UTF-8.
- `BEGIN`, `COMMIT` and `ROLLBACK` in a script or a dynamic statement. Use
  `transaction`, `read-transaction` and `savepoint`.
- `pragma` can't tell a wrong name, because SQLite ignores those.
- Cinch's effects don't tell reading a database from other input and output. All
  of it is `[IO]`.
