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

## Stand-ins

SQLite compiles a statement only if the connection has all its functions, and it
runs those in a generated column or an index for each row. The tool can't build
the program, so it gives SQLite stand-ins. One makes up a value of the right
type from its arguments. Different arguments mostly give different values, so
that a `UNIQUE` index can be tried with rows. If a migration then fails on such
a value, the message says that it was made up.

## What it costs

A call takes about 0.1 µs more than one of a function that SQLite has in C, and
0.3 µs more if the result is a text, which has to be copied. SQLite calls a
function for each row. If its arguments are constants or parameters, and it has
no effects, SQLite calls it once for the whole statement.

Functions need the compiler that's written in Rust. SQLite holds on to a
function as a machine word, and only the runtime of that compiler has a way to
turn a Cinch value into one and back.
