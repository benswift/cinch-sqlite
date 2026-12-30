# cinch-sqlite

SQLite for [Cinch](https://cinch.systems/), with SQL that's checked at build
time. You write ordinary SQL in `.sql` files, `cinch-sqlite` checks it with
SQLite itself, and the Cinch compiler then knows the type of every parameter and
result column.

The compiler also makes sure that every connection is closed, that no row is
used after SQLite has freed its memory, and that writes only run on read-write
connections. The [guarantees](docs/guarantees.md) list what's checked, when, and
what isn't.

Three programs run on this library:
[postie](https://github.com/benswift/postie), a mail search engine;
[hansard](https://github.com/benswift/hansard), a search tool for prompts sent
to coding agents; and [podunk](https://github.com/benswift/podunk), an AT
Protocol server that also uses migrations. Inline SQL inside Cinch files isn't
supported yet, and is tracked on the [roadmap](ROADMAP.md).

## Example

This is [examples/books](examples/books), which the test suite runs.
`schema.sql` defines the tables:

```sql
CREATE TABLE author (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  born INT
) STRICT;

CREATE TABLE book (
  id INTEGER PRIMARY KEY,
  author INT NOT NULL REFERENCES author,
  title TEXT NOT NULL,
  year INT NOT NULL,
  state TEXT NOT NULL DEFAULT 'unread' CHECK (state IN ('unread', 'started', 'read'))
) STRICT;
```

`statements.sql` defines the named statements and type directives:

```sql
-- table: author
-- type: author.id AuthorId, book.id BookId
-- enum: book.state State

-- name: add-book
INSERT INTO book (author, title, year) VALUES (:author, :title, :year);

-- name: books-by
SELECT book.id, title, state FROM book JOIN author ON author.id = book.author
WHERE name = :author AND year >= :since ORDER BY year;

-- name: set-state
UPDATE book SET state = :state WHERE id = :id;

-- name: shelf
SELECT name, count(book.id) AS books, max(year) AS latest
FROM author LEFT JOIN book ON book.author = author.id GROUP BY author.id ORDER BY name;
```

Running `cinch-sqlite` loads the schema into an empty in-memory database,
validates every statement against it, and writes a snapshot to `books.json`:

```sh
cinch-sqlite books.json --schema schema.sql --statements statements.sql
```

A Cinch module that imports `sqlite/reflect` and declares
`snapshot books = "books.json"` gets a typed binding for each statement, with
types for its parameters and rows. `-- table: author` also generates table types
for `author`, and `-- type:` maps author and book IDs to your own types:

```cinch
import sqlite (Conn, Error, ReadWrite, Stored, Text, Unset)
import sqlite as sqlite
import sqlite/reflect

snapshot books = "books.json"

data AuthorId
  | AuthorId I64
  deriving (Stored)

data BookId
  | BookId I64
  deriving (Stored)
```

```cinch
-- | Make the tables, add some books and read what's there.
fill: Ref (Conn ReadWrite) -> [IO] Result Error (List ShelfRow)
fill db = sqlite/transaction db (\_ -> do
  _ <-? sqlite/exec-script db schema
  egan <-? sqlite/insert db author-table
    (AuthorNew { id = Unset, name = "Greg Egan", born = Some 1961 })
  _ <-? sqlite/insert db author-table
    (AuthorNew { id = Unset, name = "Ursula K. Le Guin", born = Some 1929 })
  _ <-? sqlite/exec-each db add-book
    [AddBookParams { author = egan.id, title = "Permutation City", year = 1994 }
    , AddBookParams { author = egan.id, title = "Diaspora", year = 1997 }]
  later <-? sqlite/query db books-by (BooksByParams { author = "Greg Egan", since = 1995 })
  _ <-? sqlite/exec-each db set-state (map (\book -> SetStateParams { id = book.id, state = Read }) later)
  sqlite/query db shelf ())
```

`ShelfRow` has fields `name: String`, `books: I64`, and `latest: Option I64`.
`cinch-sqlite` infers these types and nullability from the schema and query:
`latest` is `NULL` for an author with no books, whereas `name` is never `NULL`.
Forgetting to handle a missing year, or passing a year as a string, is a
compile-time type error.

Because `book.author` references `author`, it inherits `AuthorId`, so passing a
`BookId` there fails to compile. `-- enum: book.state State` generates an enum
from the `CHECK` constraint with constructors `Unread`, `Started`, and `Read`,
and an incomplete `case` expression won't compile. Conditions such as
`EXISTS (…)` are a `Bool`, and dates have types too: see
[the rules for types](docs/sql-support.md#types-of-the-program).

Each statement's type also encodes how many rows it can return, so passing
`shelf` to `query-opt` (which expects at most one row) is a type error. SQL
mistakes fail when you run `cinch-sqlite`:

```
statements.sql:9: books-by: no such column: titel
```

The [SQL support reference](docs/sql-support.md) documents type inference,
comment directives, and Cinch identifier naming.

## Adding it to a project

The library builds with Cinch's Rust bootstrap compiler (the `seed` directory)
at the revision pinned in [tools/cinch-revision](tools/cinch-revision), and is
tested on Linux (x86-64 and ARM) and macOS.

With `cinch-sqlite` checked out beside your project, add the dependency and
compiler plugin to `package.toml`:

```toml
[dependencies]
"benswift/sqlite" = { path = "../cinch-sqlite" }

[[meta_plugins]]
module = "sqlite/reflect"
allow = ["decls", "diagnostics"]
```

The `[[meta_plugins]]` block lets `sqlite/reflect` generate declarations in
modules that import it. Build your program with:

```sh
cinch build main.cinch --no-specialise-arguments -o program
```

`--no-specialise-arguments` disables a compiler optimisation pass that can
miscompile calls to functions stored in statement records
([upstream PR 400](https://github.com/iand675/cinch/pull/400) has a fix). The
binary links against the system SQLite, which must be version 3.38 or later with
its development files installed.

Projects without a `package.toml` can symlink the modules in `src/` beside their
own sources and pass a SQLite object file to `cinch`.
[postie's setup script](https://github.com/benswift/postie/blob/main/tools/setup.sh)
uses this layout and fetches `cinch-sqlite` at a fixed commit.

### Building the tool

From a checkout of this repository, with [mise](https://mise.jdx.dev/):

```sh
mise trust
mise install
mise run setup
mise run build
```

`mise run setup` builds the compiler and SQLite under `.work` (a few minutes and
1.5 GB); `mise run build` compiles the checker to `.work/cinch-sqlite`.

If you already have `cinch` installed and a SQLite object file compiled with
`SQLITE_ENABLE_COLUMN_METADATA`, build the checker directly:

```sh
SQLITE=$PWD/sqlite3.o sh ../cinch-sqlite/tools/module.sh build checker/main.cinch "$PWD/cinch-sqlite"
```

Commit the generated JSON snapshot so builds need neither `cinch-sqlite` nor a
database. Run `cinch-sqlite` with `--check` in CI to fail if the snapshot is out
of date, and use `cinch-sqlite --dump DATABASE` to print the schema of an
existing database.

## Documentation

- [docs/examples.md](docs/examples.md): Cinch scalar and table-valued functions,
  aggregates, collations, vector search, loadable extensions, and dynamic SQL
- [docs/migrations.md](docs/migrations.md): numbered SQL migration files checked
  against the schema and applied in one transaction by `migrate`
- [docs/sql-support.md](docs/sql-support.md): type inference, comment
  directives, custom types, and Cinch naming
- [docs/guarantees.md](docs/guarantees.md): what's checked at compile time,
  what's checked at run time, and what isn't

## Working on the library

Read the [architecture guide](docs/architecture.md) for how the runtime and
checker work, and run `mise run lint` and `mise run test` to check changes.

## Licence

[Apache License 2.0 with LLVM exceptions](LICENSE), like Cinch itself.
