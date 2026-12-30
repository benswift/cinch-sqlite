# Examples

More of what the library can do, with code from the programs in
[examples](../examples).

## Scalar functions

SQL can call functions that are written in Cinch.
[examples/search](../examples/search) ranks what a search finds with one, and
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
time. [Functions of the program](sql-support.md#functions-of-the-program) has
the rest.

## Aggregates

An aggregate works on the rows of a group. [examples/habits](../examples/habits)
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

## Collations

A collation says which of two texts comes first. In
[examples/helpers](../examples/helpers) there's one that takes digits in a row
to be a number, so that `1.9` comes before `1.10`:

```sql
-- collation: by_number

-- name: since
SELECT version FROM release WHERE version >= :version ORDER BY version;
```

The column has `COLLATE by_number` in the schema, so its index has that order
too. In Cinch it's a function from two texts to an `Ordering`.

## Table-valued functions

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

## Vector search

[examples/vectors](../examples/vectors) searches notes by what they're about,
which SQLite can't do by itself:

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

## Related words

[examples/related](../examples/related) does the same with words in place of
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

## Extensions for other programs

Other programs with SQLite, such as its shell or Python, can load functions in
Cinch from a shared library. That of [examples/helpers](../examples/helpers) has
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

[The extension of examples/vectors](../examples/vectors/extension.cinch) reads
the model first, and then Python or the shell can call `embed`.
[Extensions](sql-support.md#extensions) says how to name one, and what's
different on macOS.

## SQL built at run time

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
