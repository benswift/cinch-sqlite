# Roadmap

The numbers of the milestones are those of [the plan](docs/plan.md).

## Done

- **M1, the runtime.** Connections, statements, values, cursors, transactions
  and backup, with handles that have to be closed for a program to compile.
- **M2, the schema.** The schema is read from SQLite and written to a snapshot,
  and the types for the rows of a table are generated from it at compile time.
- **M4, checked statements in files.** A wrong table, column or type in a `.sql`
  file or in a call is an error at build time. No database is required for a
  build.
- **M3, migrations.** Numbered SQL files are checked against the schema and
  tested on tables with rows. Those that are missing in a database are run with
  `migrate`.
- **M5, types.** The types of columns and parameters are inferred from the
  calculations, functions, joins, conditions and `WITH` clauses of a statement.
  Few types have to be declared.
- **M5, number of rows.** Statements that return at most one row are recognised
  by the keys of the tables, and by aggregates and limits, and only these
  statements can be passed to `query-one` and `query-opt`.
- **M7, custom types.** Columns and parameters can have types such as
  `AuthorId`, `Bool` and `Date`, and enums are generated from the strings in a
  `CHECK` constraint.
- **postie on the library.** The fixed statements of postie are checked. Its
  tests pass on Linux and macOS, and creating a complete index and searching are
  as fast as before.
- **podunk on the library.** The data of
  [podunk](https://github.com/benswift/podunk) can't be created again, so
  databases from every version are updated with migrations.
- **M9, functions and extensions.** Functions written in Cinch can be called
  from SQL: scalar and table-valued functions, aggregates, window functions and
  collations. Each one is checked by the compiler against its declaration in a
  `.sql` file. They can be added to the connections of a program, or loaded from
  a shared library in other programs, such as the `sqlite3` shell or Python.

## Later

- **M4, `sql!{}`.** The same checks for SQL inside a Cinch file. A compiler is
  required in which the text of an island is available to a rule.
- **Rules as Datalog queries.** The rules for generating types and functions
  from a snapshot are written in forms that are called legacy in Cinch's
  reference. With their replacement, `meta insert`, types and functions can't be
  generated yet in either compiler.
- **The compiler that's written in Cinch, on CI.** The tests of the library, the
  checker and the examples also pass with this compiler, at the same revision,
  with `mise run test:stage3`, apart from those with functions or tasks. Only
  the other compiler is used on CI, because Cinch's compiled standard library is
  missing in upstream's nightly builds of this one.
- **Functions with that compiler.** References from C to Cinch values can't be
  counted with it yet, so programs with application-defined functions, and
  extensions, have to be built with the compiler that's written in Rust.
- **M6, a typed query builder** for SQL that depends on the input.
- **M7, effects and protocols.** An open question is whether the use of a
  database can be expressed as an effect in Cinch, and the order of the calls in
  a transaction as a protocol.
- **Comparisons that are never true.** The strings allowed by a `CHECK`
  constraint are known, so `state = 'raed'` could be reported.
- **A ranking inside FTS5.** With the C interface of FTS5, the positions of the
  search terms in a text would be available to a Cinch function. In SQL,
  `bm25()` can already be combined with other values, such as an age.
- **M8, hardening.** Benchmarks against C and rusqlite, reading a blob in parts,
  backup in steps, interrupting a statement from another task, and the package
  itself.
