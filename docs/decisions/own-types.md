# A program's own types

SQLite holds the number of an author and the number of a book in the same way.
If a program has a type for each, the compiler finds the place where one is
passed for the other.

## Where a type is named

`-- type: author.id AuthorId` is in a file of statements, and holds for that
column in all of them. The rows of the table, what statements give, and the
parameters that are stored in the column or compared with it get the type.

A comment in the schema would be nearer to the column. But several programs can
use one schema, and the types belong to one of them.

A foreign key passes the type on. `book.author` is an `AuthorId` because it
references `author`, and `-- type: book.author INTEGER` turns that off.

## What SQLite holds for it

An instance of `Stored AuthorId I64` has a function each way. The second type is
one of the five that a reader gives: `I64`, `F64`, `String`, `Bytes` or `Value`.
The tool doesn't know the instances. It checks that the column can hold an
INTEGER, and the compiler looks for an instance with an `I64`.

A database can have a value that isn't one of the type's, written by another
program or by another version of this one. So `from-stored` gives an `Option`,
and for `None` the library makes an error with the name of the column.

## What follows from a type

From `-- type:` the tool only takes the name and whether it's an INTEGER, a TEXT
and so on. Whether a value can be NULL, how large it can be and how many rows
there are come from what SQLite makes sure of. So a wrong type can't make those
wrong.

A type stays with a value that's only passed on, as in a subquery or `max(id)`.
A calculation gives a plain value, because `id + 1` isn't the number of an
author. If two types come together, as in a `UNION` of two tables, the result is
plain as well. For a parameter that would hide a mistake, so
`book.id = :id OR author.id = :id` is an error until `-- takes:` says which it
is.

## `Bool`

SQLite's conditions give 0 or 1, so `EXISTS (…)` and `year > 1990` are a `Bool`,
and so is a parameter that stands for a condition. An INTEGER column is one if
its `CHECK` allows 0 and 1 and nothing else. The tool does that by itself,
because it adds no names to the program. `-- type:` and `-- gives:` can ask for
the INTEGER.

## Types from a `CHECK`

`-- enum: book.state State` makes a type with a constructor for each text in
`CHECK (state IN ('unread', 'started', 'read'))`. The tool only does that if a
file asks for it, because the constructors become names in the program's module.

A row can get past the constraint with `PRAGMA ignore_check_constraints`, and a
database can have an older version of the table. So a text that isn't in the
list is an error when it's read, like any other value that a type doesn't have.

A range, as in `CHECK (page BETWEEN 1 AND 1000)`, only
[tells the tool](types-of-columns.md#what-a-check-says) that `page + 1` is an
INTEGER. A type of the numbers from 1 to 1000 would need a proof wherever a
program makes one, and SQLite checks the number when it's stored.

## Dates

Only the module that has the signature or the type can have an instance that the
compiler finds by itself. A program couldn't add one for Cinch's `Date` or
`DateTime`, so the library has them.

Both are TEXT, in the form of SQLite's `date()` and `datetime()`. No other form
is read, because SQL compares the texts: `2026-12-27T10:30:00` comes after
`2026-12-27 23:59:59`. In that form texts compare as the dates do from the year
0 on. Only the fraction of a second isn't the same everywhere. With `subsec`
SQLite writes `10:30:00.000`, and without it `10:30:00`, which isn't equal to
that. Both are read, and the library writes the second.

For something else, such as a number of days, a program wraps the date in a type
of its own.

There's no instance for a `Timestamp`, which could be seconds or milliseconds,
or for a `Uuid`, which could be a TEXT or a BLOB.
