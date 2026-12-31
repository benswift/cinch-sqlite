# cinch-sqlite

SQLite for [Cinch](https://cinch.systems/), with SQL that's checked at build
time. You write ordinary SQL in `.sql` files, which are checked with SQLite
itself by running `cinch-sqlite`. The types of all parameters and result columns
are then known at compile time.

It's also a compile-time error if a connection isn't closed, if a row is used
after its memory has been freed, or if a statement that writes is run on a
read-only connection. For a list of what's checked, when, and what isn't, see
[Guarantees](docs/guarantees.md).

Programs built with it include [postie](https://github.com/benswift/postie), a
mail search engine, [hansard](https://github.com/benswift/hansard), a search
tool for prompts sent to coding agents, and
[podunk](https://github.com/benswift/podunk), an AT Protocol server in which
migrations are used too. Inline SQL inside Cinch files isn't supported yet, and
is on the [roadmap](ROADMAP.md).

## Example

This is [examples/books](examples/books), which is run in the test suite. The
tables are defined in `schema.sql`:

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

The named statements and the type directives are in `statements.sql`:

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

Run `cinch-sqlite` to check every statement against the schema, in an empty
in-memory database, and to write a snapshot to `books.json`:

```sh
cinch-sqlite books.json --schema schema.sql --statements statements.sql
```

In a Cinch module that imports `sqlite/reflect`, add the declaration
`snapshot books = "books.json"` to generate a typed binding for each statement,
with types for its parameters and rows. With `-- table: author`, types for the
table `author` are generated as well, and with `-- type:`, custom types are
declared for the IDs of authors and books:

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
-- | Create the tables, add some books and run a query.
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

The fields of `ShelfRow` are `name: String`, `books: I64` and
`latest: Option I64`. These types are inferred from the schema and the query:
`latest` is `NULL` for an author without books, whereas `name` is never `NULL`.
It's a type error if a missing year isn't handled, or if a year is passed as a
string.

`book.author` is a reference to `author`, so its type is `AuthorId` as well, and
passing a `BookId` there is a type error. With `-- enum: book.state State`, an
enum is generated from the `CHECK` constraint, with the constructors `Unread`,
`Started` and `Read`, and a `case` that doesn't cover all of them is an error.
Conditions such as `EXISTS (…)` are a `Bool`, and there are types for dates: see
[custom types](docs/sql-support.md#custom-types).

The number of rows that a statement can return is part of its type, so `shelf`
can't be passed to `query-opt`, which is for statements with at most one row.
Mistakes in the SQL are reported when you run `cinch-sqlite`, with the file, the
line, the name of the statement and the error message from SQLite, such as
`no such column: titel`.

For type inference, the comment directives and the names in Cinch, see
[SQL support](docs/sql-support.md).

## Adding it to a project

The library is built with Cinch's Rust bootstrap compiler (the `seed` directory)
at the revision in [tools/cinch-revision](tools/cinch-revision), and tested on
Linux (x86-64 and ARM) and macOS.

With `cinch-sqlite` checked out beside your project, add the dependency and
compiler plugin to `package.toml`:

```toml
[dependencies]
"benswift/sqlite" = { path = "../cinch-sqlite" }

[[meta_plugins]]
module = "sqlite/reflect"
allow = ["decls", "diagnostics"]
```

The `[[meta_plugins]]` block is the permission for `sqlite/reflect` to generate
declarations in the modules that import it. Build your program with:

```sh
cinch build main.cinch --no-specialise-arguments -o program
```

Use `--no-specialise-arguments` to turn off a compiler optimisation with which
calls to the functions in a statement can be miscompiled. The program is linked
with the system's SQLite, so version 3.38 or later has to be installed, together
with its development files.

In a project without a `package.toml`, create symbolic links to the modules in
`src/` beside your own sources, and pass an object file of SQLite to `cinch`. An
example is the
[setup script of postie](https://github.com/benswift/postie/blob/main/tools/setup.sh),
in which `cinch-sqlite` is fetched at a fixed commit.

### Building the tool

From a checkout of this repository, with [mise](https://mise.jdx.dev/):

```sh
mise trust
mise install
mise run setup
mise run build
```

Use `mise run setup` to build the compiler and SQLite in `.work`, which takes a
few minutes and over 1 GB, and `mise run build` to compile the checker to
`.work/cinch-sqlite`.

If you already have `cinch` and an object file of SQLite that was compiled with
`SQLITE_ENABLE_COLUMN_METADATA`, build the checker directly:

```sh
SQLITE=$PWD/sqlite3.o sh ../cinch-sqlite/tools/module.sh build checker/main.cinch "$PWD/cinch-sqlite"
```

Commit the generated JSON snapshot, so that neither `cinch-sqlite` nor a
database is required for a build. In CI, run `cinch-sqlite` with `--check`,
which fails if the snapshot is out of date. Use `cinch-sqlite --dump DATABASE`
to print the schema of an existing database.

## Documentation

- [docs/examples.md](docs/examples.md): scalar and table-valued functions in
  Cinch, aggregates, collations, vector search, loadable extensions, and dynamic
  SQL
- [docs/migrations.md](docs/migrations.md): numbered SQL files that are checked
  against the schema, and run in one transaction with `migrate`
- [docs/sql-support.md](docs/sql-support.md): type inference, comment
  directives, custom types, application-defined functions, and names in Cinch
- [docs/guarantees.md](docs/guarantees.md): what's checked at compile time,
  what's checked at run time, and what isn't

## Working on the library

For how the library and the checker work, see
[Architecture](docs/architecture.md). Run `mise run lint` and `mise run test` to
check changes.

## Licence

[Apache License 2.0 with LLVM exceptions](LICENSE), like Cinch itself.
