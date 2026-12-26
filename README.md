# cinch-sqlite

SQLite for [Cinch](https://cinch.systems/). A connection has to be closed, a row
can't be kept, and a connection for reading doesn't take a statement that
writes: the compiler checks all three.

```cinch
import sqlite as sqlite
import sqlite (Conn, ReadWrite, Error, Integer)

names-from: Ref (Conn ReadWrite) -> I64 -> [IO] Result Error (List String)
names-from db first =
  sqlite/query db (sqlite/dynamic "SELECT name FROM person WHERE id >= ?" (\row -> sqlite/text row 0)) [Integer first]
```

This is work in progress. [ROADMAP.md](ROADMAP.md) says what's there and what
comes next.

## Licence

[Apache License 2.0 with LLVM exceptions](LICENSE), like Cinch itself.
