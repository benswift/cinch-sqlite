# Functions in Cinch

A program can have functions for its SQL that are written in Cinch.
`-- function: slug(title TEXT) TEXT` in a file of statements says what one takes
and gives, and `add-functions` gives it to a connection.

## Why a comment declares them

The tool needs the types of a function to check the SQL that calls it, and it
doesn't read Cinch. So the comment comes first, and the compiler checks the
Cinch function against it. That's how `-- type:` works too. It's in a file of
statements because the types can be those of a program, while several programs
can share a schema.

One line holds for all files, because SQL has a single set of functions for a
connection.

## Why a record

`Functions` has a field for each function that's declared, so the compiler
reports one that's missing. A program builds the record at run time, and so a
function can keep something that it was made with, such as the two constants of
a ranking or a table that was read from a file.

The program adds the functions itself, after `open`. One program can use
databases with different schemas, and `open` has no way to tell which one it was
given.

## Effects decide where SQL can call one

An index is only right if a function always gives the same for the same
arguments. Most libraries have a flag for that, and the author of the function
has to set it correctly. In Cinch the type says whether a function has effects,
so the library sets SQLite's flags from it.

Without effects, a function is `SQLITE_DETERMINISTIC` and `SQLITE_INNOCUOUS`.
The second lets a view or a trigger call it, also in a database whose schema
isn't trusted. With `[IO]` it's `SQLITE_DIRECTONLY`: a schema that somebody else
wrote can't make the program write a file.

The types don't show what a function was made with. With another constant, or in
a newer version of the program, it can give other results than those in an
index. `REINDEX` makes the index again.

## NULL

A NULL in an argument makes the result NULL without a call, as with most of
SQLite's own functions. Otherwise nearly every function would take an `Option`
and begin with a `case`. An argument with a question mark is an `Option`, and
the function is called with its NULL too. The tool follows the same rule, so it
can tell from the arguments whether the result can be NULL.

## The state of an aggregate

An `Aggregate` is made of the state that it starts with and two pure functions:
what a row does to the state, and what the last state gives. The library keeps
the state between the rows.

The type of the state isn't in the type `Aggregate F64 (Option F64)`. Only the
program that makes one knows whether a median keeps a list or a tree, and
`Functions` would need a type parameter for each. `aggregate` hides it in a
function: the state goes to whatever takes one of any type.

A window function has a type of its own, `Window`, because it needs one function
more. A program that declares `-- window:` and has no way to take a row back
doesn't compile. For the functions that are declared with `-- aggregate:`, the
tool reads SQLite's listing of each compiled statement (`EXPLAIN`). That shows
whether a statement takes rows back, and of which function, so the tool needs no
rules of its own for frames.

## Collations

SQLite relies on an order in every index, and a comparison has no way to report
an error. So the library doesn't call the function for two texts with the same
bytes, which are always equal, and sorts those that aren't UTF-8 by itself. The
library can't check that the function gives an order.

A program that only needs a sorted result can also call a function in the
`ORDER BY`. SQLite calls that once for each row.

## Rows

To SQLite, a function that gives rows is a virtual table with hidden columns for
the arguments, and `split('a, b', ', ')` is that table with two conditions on
those columns. The library calls them `"argument 1"` and so on. If one were
called `text`, a statement that joins the function with a table that has a
`text` couldn't say `text` by itself any more. `json_each` has that problem with
`json`.

The Cinch function gives a list, which is the simplest to write. All rows of a
call are in memory then, and a `LIMIT` saves no work. A `Producer` from Cinch's
library makes one after another, but the type of its state is part of its type,
and hiding that takes more code here and in the program. That can come once
there's a function that needs it.

The library keeps its compiled statements. SQLite compiles them again if a
function that gives one value is replaced, but not if one that gives rows is. So
`add-functions` adds a function of the same name that gives one value as well.
Calling that is an error, which says that the name belongs in a `FROM`.

## Extensions

An extension has the same declarations and the same record `Functions` as a
program, so one module can serve both. `start` takes what `add-functions` takes,
and does the rest of what SQLite asks of an extension.

Its functions run on a stack of their own. On the 8 MB that a thread usually
has, a median of 300,000 numbers crashed Python, because the median asks for the
length of a list, and `list/length-nat` calls itself for each element. The
author can't be expected to know which functions of Cinch's library do that. The
second stack sets aside 1 GiB of addresses for each thread, which costs nothing
until a function needs them. Memory that one has used stays with the thread
until it ends. Changing stacks takes less than 10 ns.

The library is never unloaded, because Cinch's runtime isn't made for that.

## Stand-ins

SQLite compiles a statement only if the connection has all its functions, and it
runs those in a generated column or an index for each row. The tool can't build
the program, so it gives SQLite stand-ins. One makes up a value of the right
type from its arguments. Different arguments mostly give different values, so
that a `UNIQUE` index can be tried with rows. For an aggregate that goes for the
rows of a group. A function that gives rows gives two. If a migration then fails
on such a value, the message says that it was made up.

One for a collation compares bytes, so different texts are never equal. `--try`
works on a copy of a real database, whose indexes have the program's order. A
search with another order misses rows there, so the copy gets a `REINDEX` first.

## What it costs

A call takes about 0.1 µs more than one of a function that SQLite has in C, and
0.3 µs more if the result is a text, which has to be copied. SQLite calls a
function for each row. If its arguments are constants or parameters, and it has
no effects, SQLite calls it once for the whole statement.

For each row, an aggregate takes about 0.2 µs more than `sum`. A collation takes
about 0.15 µs more than SQLite's own for each comparison, and a sort of 100,000
rows has 1.7 million of them.

A function that gives rows takes 0.7 µs for a call and 0.2 µs for each row,
apart from its own work. `json_each`, which is in C, takes 0.1 µs and 0.04 µs.

Functions need the compiler that's written in Rust. SQLite holds on to a
function as a machine word, and only the runtime of that compiler has a way to
turn a Cinch value into one and back.
