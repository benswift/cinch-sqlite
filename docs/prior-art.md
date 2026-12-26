# Prior art

What the first milestones take from other projects, and what they don't. The
links are to the revisions that I read.

## Cinch's Postgres package

[packages/postgres](https://github.com/iand675/cinch/tree/ae44535102eb77eccb402be687284a3b89a03e5a/packages/postgres)
reads a JSON snapshot of a schema at compile time and makes types from it. This
library follows its names (`query`, `query-opt`, `query-one`, `exec`, `Conn`
with its access) and its way of making code from facts. It doesn't use the layer
below, `effect/sql/backend`, which passes each value through a buffer of bytes
as a network protocol does.

## SQLx

[SQLx](https://github.com/transact-rs/sqlx/tree/b509740f5f65c31547f9565ffbb69809926abdda)
asks the real database about each statement at compile time.

- **Taken:** SQLite itself parses the statement and finds what its names mean.
  The statement says what SQLite can't, here in a comment. The answers are in a
  file, so a build needs no database, and a command in CI makes the file again
  and compares.
- **Left out:** guessing from the bytecode of a query plan. SQLx follows what
  [`EXPLAIN`](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-sqlite/src/connection/explain.rs)
  prints to find types and NULLs. The plan changes with an index, an `ORDER BY`
  or a release of SQLite. There are open reports of
  [an answer that changes with `ORDER BY`](https://github.com/transact-rs/sqlx/issues/1126)
  and of
  [types that it can't find](https://github.com/transact-rs/sqlx/issues/3286).
- **Different:** SQLx knows only
  [how many parameters](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-sqlite/src/connection/describe.rs#L27-L98)
  a SQLite statement has. Here a parameter has the type of
  [what it's for](decisions/types-of-parameters.md), or the one that a comment
  gives it. SQLx's files leave out the schema, and a snapshot here has all of
  it.

## SQLDelight

[SQLDelight](https://github.com/sqldelight/sqldelight/tree/20a8d09f703e9bf9764e8be1b87ddebf34d948e4)
has its own SQL parser and makes Kotlin from named queries in files.

- **Taken:** a file of named statements next to the schema. The schema files
  also
  [describe the present tables](https://github.com/sqldelight/sqldelight/blob/20a8d09f703e9bf9764e8be1b87ddebf34d948e4/docs/common/migrations.md)
  while there are migrations, and a task compares the two.
- **Different:** it verifies the migrations from database files of old versions,
  which somebody has to save. Here they start from nothing, so every version
  between is tried.
- **Left out:** its own grammar of SQL, which has to follow SQLite's for ever.
  The tool here [takes SQLite's](decisions/sqlites-grammar.md).
- **A warning:** the type of a `CASE` is
  [that of its first branch](https://github.com/sqldelight/sqldelight/blob/20a8d09f703e9bf9764e8be1b87ddebf34d948e4/sqldelight-compiler/src/main/kotlin/app/cash/sqldelight/core/lang/util/ExprUtil.kt#L205).
  Here a `CASE` has a type if all of its branches have the same one. Otherwise
  that's an error that says what to write.

## Migration libraries for Rust

- **[SQLx](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-core/src/migrate/migrator.rs)**
  keeps names and checksums in a table, and stops if a file has changed or is
  missing. Each migration has a transaction of its own. The checksum is over the
  bytes of the file, so a comment can't change.
- **[rusqlite_migration](https://github.com/cljoly/rusqlite_migration/blob/5064861787f6f0d8123561eb8af94a03edbaf6d8/rusqlite_migration/src/lib.rs)**
  runs all that are missing in one transaction, as `migrate` does. It counts
  them in `user_version`, so it can't notice a changed one. It checks foreign
  keys only after migrations that ask for it.
- **[refinery](https://github.com/rust-db/refinery/blob/d0e34a38be44b4bba617116e95f33efb98309588/refinery_core/src/runner.rs)**
  also has a table with checksums, and can run all in one transaction.

None of the three compares the result with a schema, or tries a migration on
tables with rows.

## syntaqlite

[syntaqlite](https://github.com/LalitMaganti/syntaqlite/tree/ed056bad41b4caf98b6c43e33ed55b52257a5c71)
is SQLite's own grammar as a C library that gives a syntax tree. Its analyser
finds the names in a statement, and knows nothing of types or NULLs yet. The
tool uses the same grammar [without the C](decisions/sqlites-grammar.md).

## What SQLite says

SQLite's own functions answer more than I expected, and less than they seem to:

- `sqlite3_column_origin_name` and its relatives name the table and column
  behind a result, through views, subqueries and `RETURNING`.
- For the nullable side of an outer join they name the same column, whose
  `NOT NULL` doesn't hold there. So the tool
  [works out](decisions/types-of-columns.md) what can be NULL by itself, and
  uses these only to check that it has found the right columns.
