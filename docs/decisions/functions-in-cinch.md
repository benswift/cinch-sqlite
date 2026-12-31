# Application-defined functions

Functions that are written in Cinch can be called from the SQL of a program. The
types of the arguments and of the result are declared in a file of statements,
as in `-- function: slug(title TEXT) TEXT`, and the function is added to a
connection with `add-functions`.

## Declarations in comments

The types of a function are required to check the SQL in which it's called, and
Cinch code isn't read by the checker. So the comment comes first, and the Cinch
function is checked against it by the compiler. The same is done for `-- type:`.
The declaration is in a file of statements because it can contain types of the
program, while a schema can be shared by several programs.

A declaration applies to all files, because there's a single set of functions
for each connection.

## A record of functions

`Functions` has a field for each declared function, so a missing one is a
compile-time error. The record is created at run time, so a function can contain
values that were computed before, such as the two constants of a ranking or a
table that was read from a file.

The functions have to be added in the program, after `open`. Databases with
different schemas can be used in one program, and which one it is isn't known in
`open`.

## Effects

An index is only correct if a function always returns the same result for the
same arguments. In most libraries, there's a flag for this, which has to be set
correctly by the author of the function. In Cinch, the effects of a function are
part of its type, so SQLite's flags are set from the type.

A function without effects is `SQLITE_DETERMINISTIC` and `SQLITE_INNOCUOUS`.
Because of the second flag, it can be called in views and triggers, even in a
database whose schema isn't trusted. A function with `[IO]` is
`SQLITE_DIRECTONLY`, so that a schema by somebody else can't be used to write a
file with it, for example.

The values that a function contains aren't visible in its type. With another
constant, or in a newer version of the program, the results can differ from
those in an index. Use `REINDEX` to create the index again.

## NULL

If an argument is `NULL`, the result is `NULL` and the function isn't called, as
with most of SQLite's own functions. Otherwise, the arguments of nearly every
function would be an `Option`, and its code would start with a `case`. An
argument that's declared with a question mark is an `Option`, and the function
is also called for `NULL`. The same rule is used in the checker, so that it's
known from the arguments whether the result can be `NULL`.

## The state of an aggregate

An `Aggregate` consists of the initial state and two pure functions: one that
adds a row to the state, and one that returns the result for the final state.
Between the rows, the state is stored by the library.

The type of the state isn't part of the type `Aggregate F64 (Option F64)`.
Whether the state of a median is a list or a tree only matters where the
aggregate is defined, and `Functions` would otherwise require a type parameter
for each aggregate. The type is hidden in `aggregate`, with a function that
passes the state to another function for states of any type.

Window functions have a separate type, `Window`, because one more function is
required. A program in which a `-- window:` is declared without a function that
removes a row doesn't compile. For functions that are declared with
`-- aggregate:`, the bytecode of each compiled statement (`EXPLAIN`) is read by
the checker. That's enough to find out for which aggregates rows are removed
from the state, so no separate rules for frames are required.

## Collations

Every index depends on a valid order, and errors can't be reported in a
comparison. So the function isn't called for two strings with the same bytes,
which are always equal, and strings that aren't valid UTF-8 are sorted by the
library. It can't be checked that the function is a valid order.

If only the result has to be sorted, a function can also be called in the
`ORDER BY` clause. It's called once for each row then.

## Table-valued functions

In SQLite, a table-valued function is a virtual table with hidden columns for
the arguments, and `split('a, b', ', ')` is that table with two conditions on
those columns. Their names are `"argument 1"` and so on. If one of them were
called `text`, a column `text` of another table in the same statement would be
ambiguous without the name of its table. `json_each` has this problem with
`json`.

The Cinch function returns a list, which is the simplest to write. So all rows
of a call are in memory at once, and no work is saved by a `LIMIT`. With a
`Producer` from Cinch's library, rows could be created one at a time, but the
type of its state is part of its type, and more code would be required to hide
that, both here and in the program. This can be added when there's a function
for which it's required.

Compiled statements are cached by the library. In SQLite, they're compiled again
after a scalar function is replaced, but not after a table-valued function is.
So a scalar function with the same name is also added in `add-functions`.
Calling that one is an error, with the message that the name has to be used in a
`FROM` clause.

## Extensions

The declarations and the record `Functions` are the same for an extension as for
a program, so one module can be used in both. The last argument of `start` is a
function that returns the same list as the one for `add-functions`, and
everything else that's required for an extension is done in `start`.

The functions run on a separate stack. With the 8 MB that a thread usually has,
Python crashed on a median of 300,000 numbers, because the length of a list is
computed for the median, and `list/length-nat` is recursive. Authors of
extensions can't be expected to know which functions in Cinch's library are. For
the second stack, 1 GiB of address space is reserved for each thread, which
costs nothing until it's used. Memory that was used remains allocated until the
thread ends. Switching the stack takes less than 10 ns.

An extension is never unloaded, because this isn't supported by Cinch's runtime.

## Stand-ins

A statement can only be compiled in SQLite if all its functions exist on the
connection, and the functions of a generated column or an index are called for
each row. The program can't be built by the checker, so stand-ins are used
there. A stand-in returns a made-up value of the right type that depends on the
arguments. The values are mostly different for different arguments, so that a
`UNIQUE` index can be tested with rows. For an aggregate, the same applies to
the rows of a group. A table-valued function returns two rows. If a migration
fails because of such a value, it's stated in the message that the value was
made up.

In the stand-in for a collation, bytes are compared, so different strings are
never equal. With `--try`, a copy of a real database is used, whose indexes are
in the order of the program's collation. Rows would be missed there in a search
with another order, so `REINDEX` is run on the copy first.

## Performance

A call takes about 0.1 µs longer than a call of a function that's part of
SQLite, and 0.3 µs longer if the result is a string, which has to be copied. A
function is called for each row. If its arguments are constants or parameters,
and it has no effects, it's called once for the complete statement.

For each row, an aggregate takes about 0.2 µs longer than `sum`. For each
comparison, a collation takes about 0.15 µs longer than SQLite's own, and there
are 1.7 million comparisons when 100,000 rows are sorted.

A table-valued function takes 0.7 µs for a call and 0.2 µs for each row, in
addition to the time in the Cinch function. For `json_each`, which is written in
C, it's 0.1 µs and 0.04 µs.

The compiler that's written in Rust is required for application-defined
functions. They're passed to SQLite as a machine word, and only the runtime of
that compiler has functions for converting a Cinch value to one and back.
