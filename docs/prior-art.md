# Prior art

These are the ideas from other projects that were used in the first milestones,
and those that weren't. The links are to the revisions that I read.

## Cinch's Postgres package

With
[packages/postgres](https://github.com/iand675/cinch/tree/ae44535102eb77eccb402be687284a3b89a03e5a/packages/postgres),
a JSON snapshot of a schema is read at compile time, and types are generated
from it. The names in this library (`query`, `query-opt`, `query-one`, `exec`,
`Conn` with its access) and the way in which code is generated from facts are
the same. The layer below, `effect/sql/backend`, isn't used, because each value
is passed through a buffer of bytes there, as in a network protocol.

## SQLx

With
[SQLx](https://github.com/transact-rs/sqlx/tree/b509740f5f65c31547f9565ffbb69809926abdda),
each statement is checked with a real database at compile time.

- **Used here:** statements are parsed, and their names are resolved, by SQLite
  itself. What isn't available there is declared with the statement, here in a
  comment. The results are stored in a file, so no database is required for a
  build, and in CI the file is generated again and compared.
- **Not used:** guessing from the bytecode of a query plan. In SQLx, types and
  `NULL` are inferred from the output of
  [`EXPLAIN`](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-sqlite/src/connection/explain.rs).
  The plan changes with an index, an `ORDER BY` or a release of SQLite. There
  are open reports of
  [a result that changes with `ORDER BY`](https://github.com/transact-rs/sqlx/issues/1126)
  and of
  [types that can't be found](https://github.com/transact-rs/sqlx/issues/3286).
- **Different:** in SQLx, only
  [the number of parameters](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-sqlite/src/connection/describe.rs#L27-L98)
  of a SQLite statement is known. Here, a parameter has the type that follows
  from [its purpose](decisions/types-of-parameters.md), or the one that's
  declared in a comment. The schema isn't part of SQLx's files, and a snapshot
  here contains all of it.

## SQLDelight

[SQLDelight](https://github.com/sqldelight/sqldelight/tree/20a8d09f703e9bf9764e8be1b87ddebf34d948e4)
contains a separate SQL parser, and Kotlin code is generated from named queries
in files.

- **Used here:** a file of named statements next to the schema. If there are
  migrations, the schema files also
  [contain the current tables](https://github.com/sqldelight/sqldelight/blob/20a8d09f703e9bf9764e8be1b87ddebf34d948e4/docs/common/migrations.md),
  and the two are compared by a task.
- **Different:** in SQLDelight, migrations are verified with database files of
  old versions, which have to be saved by somebody. Here, they start with an
  empty database, so every version in between is tested.
- **Not used:** a separate SQL grammar, which has to be updated for every change
  of SQLite's. Here, [SQLite's own grammar](decisions/sqlites-grammar.md) is
  used.
- **To be avoided:** the type of a `CASE` is
  [that of its first branch](https://github.com/sqldelight/sqldelight/blob/20a8d09f703e9bf9764e8be1b87ddebf34d948e4/sqldelight-compiler/src/main/kotlin/app/cash/sqldelight/core/lang/util/ExprUtil.kt#L205).
  Here, a `CASE` only has a type if it's the same one for all branches.
  Otherwise, it's an error with the declaration to add.

## Migration libraries for Rust

- **[SQLx](https://github.com/transact-rs/sqlx/blob/b509740f5f65c31547f9565ffbb69809926abdda/sqlx-core/src/migrate/migrator.rs):**
  names and checksums are stored in a table, and it's an error if a file has
  changed or is missing. Each migration is run in a separate transaction. The
  checksum is computed from the bytes of the file, so comments can't be changed.
- **[rusqlite_migration](https://github.com/cljoly/rusqlite_migration/blob/5064861787f6f0d8123561eb8af94a03edbaf6d8/rusqlite_migration/src/lib.rs):**
  all missing migrations are run in one transaction, as with `migrate`. The
  number of migrations that were run is stored in `user_version`, so a changed
  one can't be noticed. Foreign keys are only checked after migrations for which
  that's turned on.
- **[refinery](https://github.com/rust-db/refinery/blob/d0e34a38be44b4bba617116e95f33efb98309588/refinery_core/src/runner.rs):**
  there's also a table with checksums, and all migrations can be run in one
  transaction.

In none of the three is the result compared with a schema, or a migration tested
on tables with rows.

## syntaqlite

[syntaqlite](https://github.com/LalitMaganti/syntaqlite/tree/ed056bad41b4caf98b6c43e33ed55b52257a5c71)
is a C library with SQLite's own grammar, which returns a syntax tree. The names
in a statement are resolved by its analyser, but types, and whether a value can
be `NULL`, aren't inferred yet. The same grammar is used here
[without the C](decisions/sqlites-grammar.md).

## SQLite's own information

More is available from SQLite's own functions than I expected, and less than it
seems:

- `sqlite3_column_origin_name` and similar functions return the table and column
  that a result comes from, even through views, subqueries and `RETURNING`.
- For the nullable side of an outer join, they return the same column, although
  its `NOT NULL` doesn't apply there. So whether a column can be `NULL` is
  [inferred](decisions/types-of-columns.md) separately, and these functions are
  only used to check that the right columns were found.
