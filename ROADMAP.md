# Roadmap

The milestones are those of [the plan](docs/plan.md). Each step says when it's
done.

## Done

- **M1, the runtime.** Connections, statements, values, cursors, transactions
  and backup, with handles that the type checker makes a program close.
- **M2, the schema.** The tool writes what SQLite says of a schema to a
  snapshot, and the compiler makes types for the rows of a table from it.
- **M4, checked statements in files.** A wrong table, column or type in a `.sql`
  file or in a call stops the build, without a database at hand.
- **M3, migrations.** The tool checks numbered SQL files against the schema and
  tries them with rows, and `migrate` runs what a database lacks.
- **M5, types.** The tool works out what a column or a parameter holds from the
  calculations, functions, joins, conditions and `WITH` of a statement. Few
  types have to be written down.
- **M5, how many rows.** The tool works out from keys, aggregates and limits
  which statements give one row at most, and `query-one` and `query-opt` only
  take those.
- **M7, a program's own types.** Columns and parameters can have types such as
  `AuthorId`, `Bool` and `Date`, and the tool makes a type from the texts that a
  CHECK constraint lists.
- **postie on the library.** Its fixed statements are checked. It passes its
  tests on Linux and macOS, and makes a full index and searches as fast as
  before.
- **podunk on the library.** The data of
  [podunk](https://github.com/benswift/podunk) can't be made again. Its
  migrations bring a database from each of its versions up to date.

## Now: M9, extensions

Functions for SQL that are written in Cinch. A program can add them to its own
connections, and any program that uses SQLite can load them from a shared
library. A line in a `.sql` file such as `-- function: slug(TEXT) TEXT` says
what one takes and gives. The tool then knows it in statements, in the schema
and in migrations, and the compiler checks the Cinch function against it.

1. **Functions of one row.** Done when statements, a schema and migrations with
   a declared function are checked, when a pure one can be used in an index and
   one with effects can't, and when a function of another type doesn't compile.
2. **Aggregates.** Done when one with a state of its own works in `GROUP BY` and
   in windows, and nothing is left behind if a statement stops halfway.
3. **Collations.** Done when a column and an index can be sorted by a Cinch
   function.
4. **Table-valued functions.** Done when a function that gives a list of rows
   can be used in a `FROM`, with checked columns.
5. **Loadable extensions.** Done when the `sqlite3` shell and Python load an
   example with one of each, on Linux and macOS.

These need the compiler that's written in Rust for now. The other one can't keep
a Cinch value in C's memory yet.

## Later

- **M4, `sql!{}`.** The same checks for SQL inside a Cinch file. It needs a
  compiler that gives a rule the text of an island.
- **The compiler that's written in Cinch, on CI.** The library, the tool and the
  examples pass their tests with it too, at the same revision, with
  `mise run test:stage3`. CI only has the other compiler, because upstream's
  nightly builds of this one come without the compiled library.
- **M6, a typed query builder** for SQL that depends on the input.
- **M7, effects and protocols.** Whether Cinch's effects can say which functions
  use a database, and its protocols the order of the calls in a transaction.
- **Comparisons that are never true.** The tool knows the texts of a CHECK, so
  it could report `state = 'raed'`.
- **M8, hardening.** Benchmarks against C and rusqlite, a blob that's read in
  parts, backup in steps, interrupting from another task, and the package
  itself.
