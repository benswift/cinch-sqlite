# How many rows a statement gives

`query-one` gives a row and `query-opt` an `Option`. If the statement has a
second row, neither has a place for it. Leaving it out would hide a mistake,
such as a search by a name that two authors have. So the type of a statement
says how many rows it can give, and these functions only take a statement that
never gives a second one.

## The types

A `Statement access rows p a` has one of these as its `rows`:

| type         | the statement                                           | functions that need it            |
| ------------ | ------------------------------------------------------- | --------------------------------- |
| `ZeroRows`   | has no columns, such as an `UPDATE` without `RETURNING` | `exec`, `exec-count`, `exec-each` |
| `ExactlyOne` | always gives one row                                    | `query-one`                       |
| `AtMostOne`  | gives one or none                                       | `query-opt`, `query-each`         |
| `ManyRows`   | could give any number, as far as the tool knows         |                                   |

`query`, `query-fold`, `open-cursor` and `query-unique` take all of them. A
statement that always gives one row is made for any `rows`, so `query-opt` takes
it too.

There's no type for "at least one", because no function could do more with it
than with `ManyRows`.

## Settled tables

Each row of a join has a row of every table in it. A table is settled if that's
always the same one, and if all of them are, the statement gives one row at
most.

A condition settles a table if it makes all columns of a key equal to something
that only depends on settled tables. So one can settle the next:

```sql
SELECT title, name FROM book JOIN author ON author.id = book.author WHERE book.id = :id;
```

The parameter settles `book`, and with it `book.author`, which settles `author`.

A table's keys are the number of a row, the primary key and the columns of each
`UNIQUE` constraint or index. A view or a subquery keeps the keys of a table if
a row of that can't come twice in its own rows, and the columns of its
`GROUP BY` or `DISTINCT` are a key as well. With an aggregate and no `GROUP BY`,
or with `LIMIT 1`, it has one row at most.

A column that always has the same value tells no rows apart, so a key doesn't
need it. A table with `id INTEGER PRIMARY KEY CHECK (id = 1)` never has a second
row, and `SELECT * FROM setting` gives one at most.

## Where a key isn't enough

- Any number of rows can have a NULL in a `UNIQUE` column. `code = :code` never
  finds those, but `code IS :code` can.
- Another collation can take different texts to be the same.
  `code = :code COLLATE NOCASE` finds both `x` and `X`.
- SQLite reads a text as a number if it's compared with one. Then `5` and `05`
  are the same.
- An index with a `WHERE` only covers some rows, and one on an expression says
  nothing of the column.
- `random()` and the like give something else for each row that SQLite looks at.
- The condition of an outer join doesn't count for the rows that the join leaves
  without a match.

The tool takes a key to be enough only if none of these is possible. Where it
can't tell, the statement has `ManyRows`.

## Changes

An `INSERT` of one row with `RETURNING` always gives that back, unless something
can pass over it: `OR IGNORE`, `DO NOTHING`, a `DO UPDATE` with a `WHERE`, a
constraint with `ON CONFLICT IGNORE`, or a trigger that calls `RAISE(IGNORE)`.
An `UPDATE` or a `DELETE` gives back one row at most if its conditions settle
the table.

## When it runs

A database can lack an index that the snapshot has, and the compiler knows
nothing of the SQL in a `dynamic` statement, which is made for any `rows`. So
the functions for one row look for another, and give the error `SeveralRows` if
there is one. After a search by a key SQLite knows at once that there's none. In
300,000 searches by the number of a row, each took 0.44 µs with that step and
without it. Without a key, SQLite has to search the rest of the table.

If any of several rows will do, `LIMIT 1` says so. If there can only be one for
a reason that isn't in the schema, `query-unique` takes any statement, and gives
`NoRow` or `SeveralRows` if that's wrong.
