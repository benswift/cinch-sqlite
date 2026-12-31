# Examples

These excerpts are from the programs in [examples](../examples), which are built
and run in the test suite. They're about calling Cinch code from SQL, and
running dynamic SQL. For schemas and typed queries, see the
[README](../README.md), and for the comment directives used below,
[SQL support](sql-support.md).

## Scalar functions

Scalar functions that are written in Cinch can be called from SQL. In
[examples/search](../examples/search), search results are ranked by BM25 with
two functions, which are declared in `statements.sql`:

```sql
-- function: word_count(body TEXT) INTEGER
-- function: score(count INTEGER, length INTEGER, average REAL, documents INTEGER, with_word INTEGER) REAL
```

Pure functions can also be used in the schema, for example in a stored generated
column:

```sql
CREATE TABLE document (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  length INTEGER NOT NULL AS (word_count(body)) STORED
) STRICT;
```

A record type `Functions` is generated from the declarations. Use
`add-functions` to add the implementations to a connection:

```cinch
-- | Add the functions first, because one of them is used in the schema.
prepare: Ref (Conn ReadWrite) -> [IO] Result Error Unit
prepare db = do
  _ <-? add-functions db (functions (Functions { word-count, score = score 1.2 0.75 }))
  _ <-? sqlite/exec-script db schema
  Ok ()
```

A missing function or a wrong type is a compile-time error. Functions with
effects are declared with `[IO]` and can't be used in a schema, because
deterministic results are required for indexes and generated columns. For
variadic arguments, errors and `NULL`, see
[Application-defined functions](sql-support.md#application-defined-functions).

## Aggregates

With an aggregate, the rows of a group are combined into one value. In
[examples/habits](../examples/habits), it's the longest streak of days for each
habit:

```sql
-- aggregate: streak(day Date) INTEGER

-- name: streaks
SELECT name, count(*) AS days, streak(day ORDER BY day) AS longest
FROM habit
GROUP BY name
ORDER BY longest DESC;
```

The arguments of `sqlite/aggregate` are the initial state, a function that adds
a row to the state, and a function that returns the result for the final state:

```cinch
-- | The longest streak, if the days are in chronological order.
streak: Aggregate Date I64
streak = sqlite/aggregate (Run { last = None, days = 0, longest = 0 }) with-day (\run -> run.longest)

with-day: Run -> Date -> Run
with-day run day =
  let days = if run.last == date/yesterday day then wrapping-add-i64 run.days 1 else 1
  in Run { last = Some day, days, longest = if days > run.longest then days else run.longest }
```

## Collations

A collation is an order for strings. In [examples/helpers](../examples/helpers),
sequences of digits are compared as numbers, so that `1.9` comes before `1.10`:

```sql
-- collation: by_number

-- name: since
SELECT version FROM release WHERE version >= :version ORDER BY version;
```

`version` is declared with `COLLATE by_number` in the schema, so its index is in
the same order. In Cinch, the type of a collation is
`String -> String -> Ordering`.

## Table-valued functions

A table-valued function returns rows, and is used in the `FROM` clause of a
query:

```sql
-- function: split(text TEXT, separator TEXT) TABLE (part TEXT)

-- name: changes
SELECT part, count(*) AS releases
FROM release, split(changed, ', ')
GROUP BY part
ORDER BY releases DESC, part;
```

Here, the type of `split` in Cinch is `String -> String -> List String`. A
function with several columns returns a list of records, and the type of these
records is generated.

## Vector search

There's no semantic search in SQLite. In
[examples/vectors](../examples/vectors), notes are searched by meaning with two
functions in Cinch, `embed` and `similarity` (the cosine similarity):

```sql
SELECT text, similarity(vector, embed(:question)) AS score
FROM note
WHERE score > 0.15
ORDER BY score DESC
LIMIT :most;
```

For example, the result for "a trip to the vet" is "The cat is due for her
vaccinations on Monday." The vectors are computed in `embed` with
[blink-8M](https://huggingface.co/minishlab/blink-8M-int8), a static embedding
table of 8 MB with one row per subword token, so no GPU is required. In an
optimised build, embedding a string of 1,700 characters takes 0.4 ms, and
comparing 100,000 vectors takes 0.15 s.

## Related words

In [examples/related](../examples/related), weighted terms are used for semantic
search instead of vectors. The table-valued function `related` returns the terms
of a string and related ones, with their weights. In an `AFTER INSERT` trigger,
they're stored in an ordinary table:

```sql
CREATE TRIGGER note_about AFTER INSERT ON note BEGIN
  INSERT INTO about (word, note, weight)
  SELECT word, new.id, weight FROM related(new.text) WHERE weight > 0.4;
END;
```

For example, the result for "My teeth hurt" is "The dentist moved to the
building next to the bank." The terms and weights come from
[shimmer](https://huggingface.co/minishlab/shimmer), a model of 1 MB. Rows are
found by the primary key of `about`, so a search in 100,000 strings takes a few
milliseconds.

The folders of these two examples only contain the parts of the models that are
required for the texts in them.

## Loadable extensions

Functions in Cinch can be compiled to a shared library for use in other programs
with SQLite, such as the `sqlite3` shell or Python. The extension in
[examples/helpers](../examples/helpers) contains the collation `by_number`, the
aggregate `median` and the function `split`:

```cinch
-- | The entry point, which is called when the extension is loaded.
init: (connection: I64) -> (message: I64) -> (api: I64) -> [IO] I32
init connection message api = start connection message api (\_ -> Ok (functions (Functions { by-number, median, split })))

foreign export ccall "sqlite3_helpers_init" init: I64 -> I64 -> I64 -> [IO] I32
```

Build the shared library and load it in `sqlite3`:

```sh
cinch build extension.cinch --shared --no-specialise-arguments -o helpers.so
sqlite3 :memory: ".load ./helpers" "SELECT part FROM split('a, b', ', ')"
```

In [examples/vectors/extension.cinch](../examples/vectors/extension.cinch), the
model is read when the extension is loaded, so that `embed` can be called from
Python or `sqlite3`. For the name of the entry point, and for macOS, see
[Extensions](sql-support.md#extensions).

## Dynamic SQL

For SQL that's assembled at run time, use `sqlite/dynamic`, with the SQL as a
string and a function that reads a row. Dynamic SQL can't be checked at compile
time, but every value is still checked when it's read:

```cinch
-- | The titles that contain all of these words.
titles-with: forall access. Ref (Conn access) -> List String -> [IO] Result Error (List String)
titles-with db words =
  let
    conditions = map (\_ -> " AND title LIKE '%' || ? || '%'") words
    sql = string/concat "SELECT title FROM book WHERE 1" (string/concat-all conditions)
  in sqlite/query db (sqlite/dynamic sql (\row -> sqlite/text row 0)) (map Text words)
```
