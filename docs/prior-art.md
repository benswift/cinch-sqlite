# Prior art

What the first milestones take from other projects, and what they don't. The links
are to the revisions that I read.

## Cinch's Postgres package

[packages/postgres](https://github.com/iand675/cinch/tree/ae44535102eb77eccb402be687284a3b89a03e5a/packages/postgres)
reads a JSON snapshot of a schema at compile time and makes types from it. This
library follows its names (`query`, `query-opt`, `query-one`, `exec`, `Conn` with
its access) and its way of making code from facts. It doesn't use the layer below,
`effect/sql/backend`, which passes each value through a buffer of bytes as a
network protocol does.

## SQLx

[SQLx](https://github.com/transact-rs/sqlx/tree/b509740f5f65c31547f9565ffbb69809926abdda)
asks the real database about each statement at compile time.

- **Taken:** SQLite itself is the parser and the judge of names. Column aliases
  such as `"name!"`, `"name?"` and `"n: INTEGER"` say what SQLite can't. The
  answers are in a file, so a build needs no database, and a command in CI makes
  the file again and compares.
- **Left out:** guessing from the bytecode of a query plan. SQLx follows what
  [`EXPLAIN`](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-sqlite/src/connection/explain.rs)
  prints to find types and NULLs. The plan changes with an index, an `ORDER BY` or
  a release of SQLite. There are open reports of
  [an answer that changes with `ORDER BY`](https://github.com/transact-rs/sqlx/issues/1126)
  and of [types that it can't find](https://github.com/transact-rs/sqlx/issues/3286).
- **Different:** SQLx knows only
  [how many parameters](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-sqlite/src/connection/describe.rs#L27-L98)
  a SQLite statement has. Here the statement gives the type of each. The key of
  SQLx's files leaves out the schema, and a snapshot here has a hash of it.

## SQLDelight

[SQLDelight](https://github.com/sqldelight/sqldelight/tree/20a8d09f703e9bf9764e8be1b87ddebf34d948e4)
has its own SQL parser and makes Kotlin from named queries in files.

- **Taken:** a file of named statements next to the schema. Its check that every
  old schema upgrades to the present one is the model for the migrations of M3.
- **Left out:** its own grammar of SQL, which has to follow SQLite's for ever.
- **A warning:** the type of a `CASE` is
  [that of its first branch](https://github.com/sqldelight/sqldelight/blob/20a8d09f703e9bf9764e8be1b87ddebf34d948e4/sqldelight-compiler/src/main/kotlin/app/cash/sqldelight/core/lang/util/ExprUtil.kt#L205).
  Here an expression whose type SQLite doesn't give is an error that says what to
  write.

## syntaqlite

[syntaqlite](https://github.com/LalitMaganti/syntaqlite/tree/ed056bad41b4caf98b6c43e33ed55b52257a5c71)
is SQLite's own grammar as a C library that gives a syntax tree. It could be the
parser for M5, which has to see inside expressions. Its analyser finds the names in
a statement, and knows nothing of types or NULLs yet. The first checker does
without a parser: it asks SQLite what a statement does, and only trusts `NOT NULL`
in statements of a simple shape.

## What SQLite says

SQLite's own functions answer more than I expected, and less than they seem to:

- `sqlite3_column_origin_name` and its relatives name the table and column behind
  a result, through views, subqueries and `RETURNING`.
- For the nullable side of an outer join they name the same column, whose
  `NOT NULL` doesn't hold there. So the origin of a column gives its type, and only
  in simple statements its nullability.
- A parameter can be written `:id(INTEGER)`. SQLite reads the whole of it as the
  name, so a type fits in the SQL itself without a comment.
