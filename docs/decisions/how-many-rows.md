# Number of rows

`query-one` returns a row, and `query-opt` an `Option`. If there's a second row,
it can't be part of either result, and ignoring it would hide a mistake, such as
a search for a name that two authors have. So the number of rows that a
statement can return is part of its type, and only statements that never return
a second row can be passed to these functions.

## Types

`rows` in `Statement access rows p a` is one of these types:

| type         | the statement                                            | functions that require it         |
| ------------ | -------------------------------------------------------- | --------------------------------- |
| `ZeroRows`   | has no columns, such as an `UPDATE` without `RETURNING`  | `exec`, `exec-count`, `exec-each` |
| `ExactlyOne` | always returns one row                                   | `query-one`                       |
| `AtMostOne`  | returns one row or none                                  | `query-opt`, `query-each`         |
| `ManyRows`   | can return any number of rows, as far as can be inferred |                                   |

Statements of all four types can be passed to `query`, `query-fold`,
`open-cursor` and `query-unique`. The type of a statement that always returns
one row allows any `rows`, so it can be passed to `query-opt` as well.

There's no type for "at least one", because it wouldn't be more useful for any
function than `ManyRows`.

## Settled tables

Each row of a join contains one row of every table in it. A table is _settled_
if this is always the same row. If all tables are settled, the statement returns
at most one row.

A table is settled by a condition in which all columns of a key are equal to
something that only depends on settled tables. So a table can be settled by
another one:

```sql
SELECT title, name FROM book JOIN author ON author.id = book.author WHERE book.id = :id;
```

Here, `book` is settled by the parameter, and with it `book.author`, by which
`author` is settled.

The keys of a table are the rowid, the primary key and the columns of each
`UNIQUE` constraint or index. A view or a subquery has the keys of a table if
none of the table's rows can occur twice in its result, and the columns of its
`GROUP BY` or `DISTINCT` are a key as well. With an aggregate and no `GROUP BY`,
or with `LIMIT 1`, it has at most one row.

Rows can't be distinguished by a column that always has the same value, so no
condition is required for such a column in a key. A table with
`id INTEGER PRIMARY KEY CHECK (id = 1)` never has a second row, and
`SELECT * FROM setting` returns at most one.

## When a key isn't enough

- `NULL` can occur in any number of rows of a `UNIQUE` column. These rows never
  match `code = :code`, but they can match `code IS :code`.
- Different strings can be equal in another collation.
  `code = :code COLLATE NOCASE` matches both `x` and `X`.
- A string is converted to a number if it's compared with a numeric column. Then
  `5` and `05` are equal.
- An index with a `WHERE` clause only covers some of the rows, and an index on
  an expression isn't one on the column.
- The result of `random()` and similar functions is different for each row
  that's compared.
- The condition of an outer join doesn't apply to the rows without a match.

A key is only considered to be enough if none of these is possible. In case of
doubt, the statement has the type `ManyRows`.

## Statements that write

An `INSERT` of one row with `RETURNING` always returns this row, unless it can
be skipped: with `OR IGNORE`, `DO NOTHING`, a `DO UPDATE` with a `WHERE` clause,
a constraint with `ON CONFLICT IGNORE`, or a trigger that calls `RAISE(IGNORE)`.
An `UPDATE` or a `DELETE` returns at most one row if the table is settled by its
conditions.

## At run time

An index in the snapshot can be missing in a database, and the SQL of a
`dynamic` statement, whose type allows any `rows`, isn't known to the compiler.
So the functions for one row check for another one, and return the error
`SeveralRows` if there is one. After a search by a key, no other row is read for
this: in 300,000 searches by rowid, each took 0.44 µs with this check and
without it. Without a key, the rest of the table has to be searched.

If any of several rows is fine, add `LIMIT 1`. If there can only be one for a
reason that isn't in the schema, use `query-unique`. Any statement can be passed
to it, and the error is `NoRow` or `SeveralRows` if the assumption is wrong.
