# SQLite's own grammar

To infer the type of an expression, SQL has to be parsed in the same way as in
SQLite. If `a IS NOT b = c`, or a name that's also a keyword, were parsed
differently, the result could be a wrong type.

SQLite's parser is generated with Lemon, and the source of each release contains
the generated tables, with the text of every rule. They're copied to
`checker/grammar.cinch` with `tools/grammar.py`, and used in
`checker/parse.cinch` in the same way as in SQLite's parser. So the new syntax
of a release is available after copying the tables again, and `lint` fails if
the copy is out of date. SQLite's source is in the public domain.

Alternatives:

- A parser written by hand. It would have to be updated for every change of
  SQLite's grammar, and differences might not be noticed by anybody.
- [syntaqlite](https://github.com/LalitMaganti/syntaqlite), a C library with the
  same grammar. C is allowed in the checker, but a separate build and a function
  for each kind of node would be required.
- The bytecode that's printed with `EXPLAIN`. It changes with an index, an
  `ORDER BY` or a release of SQLite.
