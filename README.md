# cinch-sqlite

SQLite for [Cinch](https://cinch.systems/), with SQL that's checked when a
program is built. You write ordinary SQL in files, a tool checks it with SQLite
itself, and the compiler then knows the type of each parameter and column.

The compiler also checks that a program closes every connection, that it doesn't
keep a row whose memory SQLite frees, and that it only writes with a connection
that's open for writing. [docs/guarantees.md](docs/guarantees.md) lists what is
checked, when, and what isn't.

Three programs run on this library:
[postie](https://github.com/benswift/postie), a search engine for mail,
[hansard](https://github.com/benswift/hansard), a search for what you typed to
coding agents, and [podunk](https://github.com/benswift/podunk), a server for
the AT Protocol, which also uses the migrations. There's no way yet to write SQL
inside a Cinch file. [ROADMAP.md](ROADMAP.md) has the plans.

## Example

This is [examples/books](examples/books), which the tests run. `schema.sql` has
the tables:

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

`statements.sql` has the statements, each with a name:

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

This makes the tables in an empty database, checks the statements there and
writes `books.json`:

```sh
cinch-sqlite books.json --schema schema.sql --statements statements.sql
```

A Cinch module that names `books.json` has a value for each statement, with
types for what it takes and gives. `-- table: author` asks for the types of that
table's rows too, and `-- type:` names types that the program has for the
numbers of authors and books:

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

A `ShelfRow` has a `name` that's a `String`, `books` as an `I64` and `latest` as
an `Option I64`. The tool has worked that out from the tables: `latest` is NULL
for an author without books, and `name` never is. Leaving out the check for a
missing year, or passing the year as text, is a type error.

`book.author` is an `AuthorId` as well, because it references `author`, so the
compiler finds it if a program passes the number of a book there. `State` is
made from the `CHECK`, with the constructors `Unread`, `Started` and `Read`. A
`case` that leaves one out doesn't compile. Conditions such as `EXISTS (…)` are
a `Bool`, and there are types for dates.
[Types of the program](docs/sql-support.md#types-of-the-program) has the rest.

The type of a statement also says how many rows it can give, so `query-opt`,
which gives one row or none, doesn't take `shelf`. A mistake in the SQL is an
error from the tool:

```
statements.sql:7: books-by: no such column: titel
```

[docs/sql-support.md](docs/sql-support.md) says what the tool can tell by
itself, what the comments can say, and how names are made.

## Functions in Cinch

SQL can call functions that are written in Cinch.
[examples/search](examples/search) ranks what a search finds with one, and
`statements.sql` says what it takes and gives:

```sql
-- function: word_count(body TEXT) INTEGER
-- function: score(count INTEGER, length INTEGER, average REAL, documents INTEGER, with_word INTEGER) REAL
```

The schema can use such a function as well:

```sql
CREATE TABLE document (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  length INTEGER NOT NULL AS (word_count(body)) STORED
) STRICT;
```

The compiler makes the type `Functions` from those lines, and the program gives
the functions to its connection:

```cinch
-- | Give the connection the functions first, because the schema needs one of them.
prepare: Ref (Conn ReadWrite) -> [IO] Result Error Unit
prepare db = do
  _ <-? add-functions db (functions (Functions { word-count, score = score 1.2 0.75 }))
  _ <-? sqlite/exec-script db schema
  Ok ()
```

A program with a function that's missing, or that has other types, doesn't
compile. A function with effects needs `[IO]` in its line, and then the schema
can't call it, because an index needs the same result for the same row each
time. [Functions of the program](docs/sql-support.md#functions-of-the-program)
has the rest.

An aggregate works on the rows of a group. [examples/habits](examples/habits)
counts the most days in a row on which somebody did something:

```sql
-- aggregate: streak(day Date) INTEGER

-- name: streaks
SELECT name, count(*) AS days, streak(day ORDER BY day) AS longest
FROM habit
GROUP BY name
ORDER BY longest DESC;
```

In Cinch that's a state to start with, what a row does to the state, and what
the last state gives:

```cinch
-- | The most days in a row, if they come in their order.
streak: Aggregate Date I64
streak = sqlite/aggregate (Run { last = None, days = 0, longest = 0 }) with-day (\run -> run.longest)

with-day: Run -> Date -> Run
with-day run day =
  let days = if run.last == date/yesterday day then wrapping-add-i64 run.days 1 else 1
  in Run { last = Some day, days, longest = if days > run.longest then days else run.longest }
```

A collation says which of two texts comes first. In
[examples/helpers](examples/helpers) there's one that takes digits in a row to
be a number, so that `1.9` comes before `1.10`:

```sql
-- collation: by_number

-- name: since
SELECT version FROM release WHERE version >= :version ORDER BY version;
```

The column has `COLLATE by_number` in the schema, so its index has that order
too. In Cinch it's a function from two texts to an `Ordering`.

A function can also give rows, and a statement reads those in its `FROM`:

```sql
-- function: split(text TEXT, separator TEXT) TABLE (part TEXT)

-- name: changes
SELECT part, count(*) AS releases
FROM release, split(changed, ', ')
GROUP BY part
ORDER BY releases DESC, part;
```

In Cinch that's a `String -> String -> List String`. If the rows have several
columns, it gives a list of records.

[examples/vectors](examples/vectors) searches notes by what they're about, which
SQLite can't do by itself:

```sql
SELECT text, similarity(vector, embed(:question)) AS score
FROM note
WHERE score > 0.15
ORDER BY score DESC
LIMIT :most;
```

The question "a trip to the vet" finds "The cat is due for her vaccinations on
Monday." `embed` makes a vector of a text with
[blink-8M](https://huggingface.co/minishlab/blink-8M-int8), a table of 8 MB with
a row of numbers for each piece of a word, so it doesn't need a GPU. In an
optimised build that takes 0.4 ms for a text of 1,700 characters, and a search
through 100,000 vectors takes 0.15 s.

[examples/related](examples/related) does the same with words in place of
vectors. Its function `related` gives the words that a text is about, its own
and others that go with them, and a trigger keeps those in an ordinary table:

```sql
CREATE TRIGGER note_about AFTER INSERT ON note BEGIN
  INSERT INTO about (word, note, weight)
  SELECT word, new.id, weight FROM related(new.text) WHERE weight > 0.4;
END;
```

"My teeth hurt" then finds "The dentist moved to the building next to the bank."
The words come from [shimmer](https://huggingface.co/minishlab/shimmer), a model
of 1 MB. A search looks them up by the table's key, so with 100,000 texts it
takes a few milliseconds.

### For other programs

Other programs with SQLite, such as its shell or Python, can load functions in
Cinch from a shared library. That of [examples/helpers](examples/helpers) has
the collation, a median and the split:

```cinch
-- | SQLite calls this when a connection loads the extension.
init: (connection: I64) -> (message: I64) -> (api: I64) -> [IO] I32
init connection message api = start connection message api (\_ -> Ok (functions (Functions { by-number, median, split })))

foreign export ccall "sqlite3_helpers_init" init: I64 -> I64 -> I64 -> [IO] I32
```

This builds it and loads it into SQLite's shell:

```sh
cinch build extension.cinch --shared --no-specialise-arguments -o helpers.so
sqlite3 :memory: ".load ./helpers" "SELECT part FROM split('a, b', ', ')"
```

[The extension of examples/vectors](examples/vectors/extension.cinch) reads the
model first, and then Python or the shell can call `embed`.
[Extensions](docs/sql-support.md#extensions) says how to name one, and what's
different on macOS.

## Migrations

A program whose databases should outlive a version of it keeps every change to
the tables in a numbered file. [examples/notes](examples/notes) has three, and
this is the second, `migrations/0002-tags.sql`:

```sql
CREATE TABLE tag (
  note INT NOT NULL REFERENCES note ON DELETE CASCADE,
  name TEXT NOT NULL,
  PRIMARY KEY (note, name)
) STRICT, WITHOUT ROWID;
```

The tool runs them and compares what they make with `schema.sql`. It also tries
each new one on tables with rows, where many mistakes first show:

```sh
cinch-sqlite notes.json --schema schema.sql --migrations migrations/*.sql --statements statements.sql
```

`migrate` then runs those that a database lacks, in one transaction:

```cinch
-- | Open the notes, and bring the file to the tables that this program was built with.
open-notes: String -> [IO] Result Error (Conn ReadWrite)
open-notes path = do
  db <-? sqlite/open path
  updated <- sqlite/migrate (borrow db) migrations
  case updated of
    Ok _ -> Ok db
    Err failed -> do
      sqlite/close db
      Err failed
```

[docs/migrations.md](docs/migrations.md) is the guide.

## SQL that's put together at run time

`dynamic` makes a statement of any text, with a function that reads a row. The
compiler can't check that SQL, but each value is still checked when it's read:

```cinch
-- | The titles that have all of these words in them.
titles-with: forall access. Ref (Conn access) -> List String -> [IO] Result Error (List String)
titles-with db words =
  let
    conditions = map (\_ -> " AND title LIKE '%' || ? || '%'") words
    sql = string/concat "SELECT title FROM book WHERE 1" (string/concat-all conditions)
  in sqlite/query db (sqlite/dynamic sql (\row -> sqlite/text row 0)) (map Text words)
```

## Adding it to a project

The library builds with Cinch's bootstrap compiler, the Rust program in Cinch's
`seed` folder, at the revision in [tools/cinch-revision](tools/cinch-revision).
It's tested on Linux (x86-64 and ARM) and on macOS.

With a checkout of this repository beside your project, add this to your
`package.toml`:

```toml
[dependencies]
"benswift/sqlite" = { path = "../cinch-sqlite" }

[[meta_plugins]]
module = "sqlite/reflect"
allow = ["decls", "diagnostics"]
```

The second part lets the library add declarations to modules that import
`sqlite/reflect`. Then build with

```sh
cinch build main.cinch --no-specialise-arguments -o program
```

One of the compiler's passes can call a statement's functions wrongly, and that
option turns the pass off.
[Pull request 400](https://github.com/iand675/cinch/pull/400) fixes it. The
program links the system's SQLite, which has to be 3.38 or later with its
development files.

A project without a `package.toml` can have links to the files in `src` beside
its own, and pass the compiler an object file of SQLite's. postie does that,
with [a script](https://github.com/benswift/postie/blob/main/tools/setup.sh)
that fetches this repository at a fixed commit.

### Building the tool

In a checkout of this repository, with [mise](https://mise.jdx.dev/):

```sh
mise trust
mise install
mise run setup
mise run build
```

`mise run setup` builds the compiler and SQLite under `.work`, which takes a few
minutes and 1.5 GB. `mise run build` makes the tool, `.work/cinch-sqlite`.

If you have the compiler already, this builds the tool with that and with an
object file of SQLite's, compiled with `SQLITE_ENABLE_COLUMN_METADATA`:

```sh
SQLITE=$PWD/sqlite3.o sh ../cinch-sqlite/tools/module.sh build checker/main.cinch "$PWD/cinch-sqlite"
```

Commit the JSON file, so that a build needs neither the tool nor a database. In
CI, run the tool with `--check`, which fails if the file is out of date.
`cinch-sqlite --dump DATABASE` prints the schema of a database that you have.

## Working on the library

[docs/architecture.md](docs/architecture.md) explains how it works.
`mise run lint` and `mise run test` check it.

## Licence

[Apache License 2.0 with LLVM exceptions](LICENSE), like Cinch itself.
