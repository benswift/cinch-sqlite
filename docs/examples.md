# Examples

These excerpts come from the runnable programs in [examples](../examples), built
and checked by the test suite. They cover calling Cinch code from SQL and
running dynamic SQL; the [README](../README.md) introduces schemas and typed
queries, and [sql-support.md](sql-support.md) is the reference for the
directives used below.

## Scalar functions

SQL can call scalar functions written in Cinch.
[examples/search](../examples/search) ranks search results by BM25 with two
functions declared in `statements.sql`:

```sql
-- function: word_count(body TEXT) INTEGER
-- function: score(count INTEGER, length INTEGER, average REAL, documents INTEGER, with_word INTEGER) REAL
```

Pure functions also work in the schema, such as in a stored generated column:

```sql
CREATE TABLE document (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  length INTEGER NOT NULL AS (word_count(body)) STORED
) STRICT;
```

`sqlite/reflect` generates a `Functions` record type from those declarations,
and `add-functions` registers the implementations on a connection:

```cinch
-- | Give the connection the functions first, because the schema needs one of them.
prepare: Ref (Conn ReadWrite) -> [IO] Result Error Unit
prepare db = do
  _ <-? add-functions db (functions (Functions { word-count, score = score 1.2 0.75 }))
  _ <-? sqlite/exec-script db schema
  Ok ()
```

Missing functions or mismatched signatures fail to compile. Effectful functions
need `[IO]` and can't be called from a schema, since indexes and generated
columns require deterministic results (see
[variadic arguments, error returns, and `NULL` handling](sql-support.md#functions-of-the-program)).

## Aggregates

Aggregates fold each group's rows into one value.
[examples/habits](../examples/habits) computes each habit's longest daily
streak:

```sql
-- aggregate: streak(day Date) INTEGER

-- name: streaks
SELECT name, count(*) AS days, streak(day ORDER BY day) AS longest
FROM habit
GROUP BY name
ORDER BY longest DESC;
```

In Cinch, `sqlite/aggregate` takes an initial state, a step function, and a
function that turns the final state into the result:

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

A collation defines the sort order for strings.
[examples/helpers](../examples/helpers) compares runs of digits numerically so
`1.9` sorts before `1.10`:

```sql
-- collation: by_number

-- name: since
SELECT version FROM release WHERE version >= :version ORDER BY version;
```

Because `version` has `COLLATE by_number` in the schema, its index uses that
order too. In Cinch, a collation has type `String -> String -> Ordering`.

## Table-valued functions

A table-valued function returns rows that a query can read in `FROM`:

```sql
-- function: split(text TEXT, separator TEXT) TABLE (part TEXT)

-- name: changes
SELECT part, count(*) AS releases
FROM release, split(changed, ', ')
GROUP BY part
ORDER BY releases DESC, part;
```

Here `split` has Cinch type `String -> String -> List String`; multi-column
functions return a list of generated row records.

## Vector search

[examples/vectors](../examples/vectors) adds semantic search over notes, which
SQLite lacks, using `embed` and cosine `similarity` in Cinch:

```sql
SELECT text, similarity(vector, embed(:question)) AS score
FROM note
WHERE score > 0.15
ORDER BY score DESC
LIMIT :most;
```

Querying "a trip to the vet" matches "The cat is due for her vaccinations on
Monday." `embed` computes a vector with
[blink-8M](https://huggingface.co/minishlab/blink-8M-int8), an 8 MB static
embedding table with one row per subword token, so it runs without a GPU. In an
optimised build, embedding a 1,700-character string takes 0.4 ms, and scanning
100,000 vectors takes 0.15 s.

## Related words

[examples/related](../examples/related) does semantic search with weighted terms
instead of vectors. Its `related` table-valued function returns a string's own
and related terms with weights, and an `AFTER INSERT` trigger stores them in an
ordinary table:

```sql
CREATE TRIGGER note_about AFTER INSERT ON note BEGIN
  INSERT INTO about (word, note, weight)
  SELECT word, new.id, weight FROM related(new.text) WHERE weight > 0.4;
END;
```

Querying "My teeth hurt" matches "The dentist moved to the building next to the
bank." The terms and weights come from
[shimmer](https://huggingface.co/minishlab/shimmer), a 1 MB model. Lookups use
the primary key on `about`, so searching 100,000 strings takes a few
milliseconds.

The folders of these two examples only hold the parts of the models that their
own texts need.

## Loadable extensions

Cinch functions can be compiled into a shared library for other SQLite hosts
such as the `sqlite3` shell or Python. The extension in
[examples/helpers](../examples/helpers) exports the `by_number` collation, a
`median` aggregate, and `split`:

```cinch
-- | SQLite calls this when a connection loads the extension.
init: (connection: I64) -> (message: I64) -> (api: I64) -> [IO] I32
init connection message api = start connection message api (\_ -> Ok (functions (Functions { by-number, median, split })))

foreign export ccall "sqlite3_helpers_init" init: I64 -> I64 -> I64 -> [IO] I32
```

Build the shared library and load it in `sqlite3`:

```sh
cinch build extension.cinch --shared --no-specialise-arguments -o helpers.so
sqlite3 :memory: ".load ./helpers" "SELECT part FROM split('a, b', ', ')"
```

[examples/vectors/extension.cinch](../examples/vectors/extension.cinch) loads
its model at init time so Python or `sqlite3` can call `embed`
([entry-point naming and macOS notes](sql-support.md#extensions)).

## Dynamic SQL

For SQL built at run time, `sqlite/dynamic` takes a SQL string and a row decoder
function. The compiler can't check dynamic SQL, but every value is still checked
when read:

```cinch
-- | The titles that have all of these words in them.
titles-with: forall access. Ref (Conn access) -> List String -> [IO] Result Error (List String)
titles-with db words =
  let
    conditions = map (\_ -> " AND title LIKE '%' || ? || '%'") words
    sql = string/concat "SELECT title FROM book WHERE 1" (string/concat-all conditions)
  in sqlite/query db (sqlite/dynamic sql (\row -> sqlite/text row 0)) (map Text words)
```
