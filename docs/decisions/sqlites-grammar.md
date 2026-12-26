# SQLite's own grammar

To find the type of an expression, the tool has to read SQL as SQLite does. A
wrong reading of `a IS NOT b = c`, or of a name that's also a keyword, could give a
type that isn't true.

SQLite's parser is made by Lemon, and the source of each release has the tables that
Lemon makes, with the text of every rule. `tools/grammar.py` copies them into
`checker/grammar.cinch`, and `checker/parse.cinch` goes through them as SQLite's own
parser does. So a new release of SQLite brings its new syntax along, and `lint` says
when the copy is out of date. SQLite's source is in the public domain.

What else would have been possible:

- A parser written by hand. It would have to follow SQLite's grammar for ever, and
  could differ from it in ways that nobody notices.
- [syntaqlite](https://github.com/LalitMaganti/syntaqlite), which has the same
  grammar as a C library. The tool may use C, but it would need a build of its own
  and a function for each kind of node.
- The bytecode that `EXPLAIN` prints. It changes with an index, an `ORDER BY` or a
  release of SQLite.
