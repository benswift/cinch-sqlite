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

## Now

- **postie on the library.** Its fixed statements are checked. It passes its
  tests on Linux, and makes a full index and searches as fast as before. Done
  when that's reviewed and has passed on macOS.

## Later

- **M3, migrations.** Ordered SQL files, checksums, a check that each old schema
  upgrades to the present one. It needs a program with data that can't be made
  again, and [podunk](https://github.com/benswift/podunk) has some.
- **M4, `sql!{}`.** The same checks for SQL inside a Cinch file. It needs a
  compiler that gives a rule the text of an island.
- **The compiler that's written in Cinch.** The example builds with it at
  `75424ede` and gives the same output, once all modules are in one file. The
  tests don't yet, because it has a `Show` for lists that clashes with theirs.
  Done when all tests pass with both compilers in CI.
- **M5, analysis.** Types of expressions, more parameters, columns that an outer
  join leaves alone, and how many rows a statement can give, so that fewer of
  them have to be written down.
- **M6, a typed query builder** for SQL that depends on the input.
- **M7, codecs** for a program's own types, and types from CHECK constraints.
- **M8, hardening.** Benchmarks against C and rusqlite, a blob that's read in
  parts, backup in steps, interrupting from another task, SQL functions written
  in Cinch, and the package itself.
