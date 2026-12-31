# Custom types

In SQLite, the ID of an author and the ID of a book are both integers. With a
separate type for each, it's a compile-time error to pass one in place of the
other.

## Declarations

`-- type: author.id AuthorId` is written in a file of statements, and applies to
this column in all of them. It's the type in the rows of the table, in the
results of statements, and of the parameters that are stored in the column or
compared with it.

A comment in the schema would be closer to the column. But a schema can be used
by several programs, and the types belong to one of them.

The type also applies to foreign keys. `book.author` is an `AuthorId` because it
refers to `author`. Use `-- type: book.author INTEGER` to turn that off.

## Conversion

An instance of `Stored AuthorId I64` has a function for each direction. The
second type is one of the five that can be read from a row: `I64`, `F64`,
`String`, `Bytes` or `Value`. The instances aren't known to the checker. It's
only checked there that `INTEGER` is possible for the column, and an instance
for `I64` is then required by the compiler.

A database can contain a value that isn't valid for the type, written by another
program or by another version of this one. So `from-stored` returns an `Option`,
and `None` is reported as an error with the name of the column.

## Influence on type inference

Only the name of the type and the storage class (`INTEGER`, `TEXT` and so on)
are taken from `-- type:`. Whether a column can be `NULL`, the range of its
values and the number of rows only depend on what's guaranteed by SQLite. So
these can't be wrong because of a wrong type.

The type is preserved if a value is only passed on, as in a subquery or
`max(id)`. The result of a calculation has a plain type, because `id + 1` isn't
the ID of an author. If two types are combined, as in a `UNION` of two tables,
the result has a plain type as well. For a parameter, a mistake would go
unnoticed that way, so `book.id = :id OR author.id = :id` is an error unless the
type is declared with `-- takes:`.

## `Bool`

The result of a condition in SQLite is 0 or 1, so `EXISTS (…)` and `year > 1990`
are a `Bool`, and so is a parameter that's used as a condition. An `INTEGER`
column is a `Bool` if 0 and 1 are the only values allowed by its `CHECK`
constraint. This is done without a declaration, because no names are added to
the program. Use `-- type:` or `-- gives:` if you want the `INTEGER`.

## Enums from a `CHECK` constraint

With `-- enum: book.state State`, a type is generated with a constructor for
each string in `CHECK (state IN ('unread', 'started', 'read'))`. This is only
done if it's declared in a file, because the constructors become names in the
module of the program.

With `PRAGMA ignore_check_constraints`, there can be rows that violate the
constraint, and a database can contain an older version of the table. So a
string that isn't in the list is an error when it's read, like any other value
that isn't valid for a type.

A range, as in `CHECK (page BETWEEN 1 AND 1000)`, is only used to
[infer](types-of-columns.md#check-constraints) that `page + 1` is an `INTEGER`.
For a type with the numbers from 1 to 1000, a proof would be required wherever a
value is created in a program, and the number is checked by SQLite when it's
stored.

## Dates

An instance is only found by the compiler if it's in the module of the signature
or of the type. So instances for Cinch's `Date` and `DateTime` can't be defined
in a program, and they're part of the library.

Both are stored as `TEXT`, in the format of SQLite's `date()` and `datetime()`.
No other format can be read, because the strings are compared in SQL:
`2026-12-27T10:30:00` comes after `2026-12-27 23:59:59`. In this format, the
order of the strings is the order of the dates, from the year 0 on. Only
fractions of a second can be written in two ways: with `subsec`, the result in
SQLite is `10:30:00.000`, and without it `10:30:00`, and these two aren't equal.
Both can be read, and the second is used for writing.

For other formats, such as a number of days, wrap the date in a type of your
own.

There's no instance for a `Timestamp`, which could be stored in seconds or
milliseconds, or for a `Uuid`, which could be a `TEXT` or a `BLOB`.
