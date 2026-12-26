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
- **postie on the library.** Its fixed statements are checked. It passes its
  tests on Linux and macOS, and makes a full index and searches as fast as
  before.

## Later

- **M3 in a program that needs it.** The data of
  [podunk](https://github.com/benswift/podunk) can't be made again, so its
  tables are the first test of the migrations. Done when it upgrades a database
  of each of its versions with them.
- **M4, `sql!{}`.** The same checks for SQL inside a Cinch file. It needs a
  compiler that gives a rule the text of an island.
- **The compiler that's written in Cinch.** The test programs and the example
  pass with it too, at the same revision, with `mise run test:stage3 FOLDER`.
  `cinch-sqlite` doesn't build with it yet, because it can't tell the type of a
  record in some of the tool's lambdas. Done when it does, and CI runs both
  compilers.
- **M5, analysis.** Types of expressions, more parameters, columns that an outer
  join leaves alone, and how many rows a statement can give, so that fewer of
  them have to be written down.
- **M6, a typed query builder** for SQL that depends on the input.
- **M7, codecs** for a program's own types, and types from CHECK constraints.
- **M8, hardening.** Benchmarks against C and rusqlite, a blob that's read in
  parts, backup in steps, interrupting from another task, SQL functions written
  in Cinch, and the package itself.
