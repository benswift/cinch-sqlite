# Roadmap

The milestones are those of [the plan](docs/plan.md). Each step says when it's
done.

## Done

- **M1, the runtime.** Connections, statements, values, cursors, transactions
  and backup, with handles that the type checker makes a program close.

## Now

1. **M2, the schema.** The tool writes what SQLite says of a schema to a
   snapshot, and the compiler makes types from it. Done when a program inserts
   and reads a row of a STRICT table with generated types only, and a change to
   the schema that the program doesn't follow is a compile error.
2. **M4, checked statements in files.** Done when a wrong table, column or type
   in a `.sql` file or in the call to it stops the build, without a database at
   hand.
3. **postie on the library.** Done when its fixed statements are checked, its
   tests pass on Linux and macOS, and it's at most 5% slower.

## Later

- **M3, migrations.** Ordered SQL files, checksums, a check that each old schema
  upgrades to the present one. It needs a program with data that can't be made
  again, and [podunk](https://github.com/benswift/podunk) has some.
- **M4, `sql!{}`.** The same checks for SQL inside a Cinch file. It needs a
  compiler that gives a rule the text of an island.
- **M5, analysis.** Types of parameters and expressions, nullability after outer
  joins, and how many rows a statement can give, so that fewer have to be
  written down. Random schemas and statements test it against SQLite.
- **M6, a typed query builder** for SQL that depends on the input.
- **M7, codecs** for a program's own types, and types from CHECK constraints.
- **M8, hardening.** Benchmarks against C and rusqlite, a blob that's read in
  parts, backup in steps, interrupting from another task, SQL functions written in
  Cinch, and the package itself.
