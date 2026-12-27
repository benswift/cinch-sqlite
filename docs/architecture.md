# Architecture

There's a library of Cinch modules in `src`, and a tool, `cinch-sqlite`, in
`checker`. The tool is a Cinch program that uses the library. It tells the
compiler about a schema and its statements by way of a JSON file, the snapshot:

1. The tool runs the schema files on an empty database in memory. It asks SQLite
   about the tables, and lets it compile each statement.
2. It works out what each parameter and column holds and what everything is
   called in Cinch, and writes that to the snapshot.
3. A module names the snapshot, as in `snapshot people = "people.json"`. The
   compiler reads the file, and the rules in `sqlite/reflect` make types and
   values from it.

So the compiler needs no database, and a change to the schema shows in the diff
of the snapshot.

## The library

`src/sqlite.cinch` exports the parts that programs use. Each module depends only
on those above it:

| module        | what it has                                                          |
| ------------- | -------------------------------------------------------------------- |
| `ffi`         | SQLite's C functions, and the few memory accesses that they need     |
| `error`       | `Error`, and how to make one from what SQLite says                   |
| `value`       | `Value`, one of SQLite's five storage classes                        |
| `row`         | `Row`, the functions that read a column, and views of text and blobs |
| `time`        | dates and times in the form of SQLite's own functions                |
| `stored`      | `Stored`, which says what SQLite holds for a type, and deriving it   |
| `function`    | `Function`, which reads the arguments of a call from SQL and answers |
| `cache`       | the compiled statements of a connection                              |
| `script`      | running a text of several statements                                 |
| `conn`        | `Conn`, opening, closing and settings                                |
| `keep`        | a Cinch value that C holds for a while                               |
| `virtual`     | what SQLite calls to read the rows that a function gives             |
| `extend`      | `add-functions`, which gives functions to a connection               |
| `statement`   | `Statement`, the functions that run one, and `Cursor`                |
| `table`       | `Table`, and a row's `insert`, `find`, `update` and `delete`         |
| `transaction` | `transaction`, `read-transaction` and `savepoint`                    |
| `backup`      | `backup`                                                             |
| `migration`   | `Migration`, `migrate`, and what the schema of a database is         |
| `catalog`     | the facts in a snapshot, as tables that the compiler can query       |
| `reflect`     | the rules that make declarations from those facts                    |

### Statements

Everything that runs is a `Statement access rows p a`: SQL text, a function that
turns a `p` into the values of the parameters, and one that reads an `a` from a
row. `reflect` makes one from each checked statement, and `dynamic` makes one
from any text. A statement holds no memory of SQLite's, so a program can keep it
as a constant. `query`, `exec` and the others compile the text on first use and
find it in the connection's cache after that.

`access` says which connections it runs on. A statement that only reads is made
for any `access`, and one that writes for `ReadWrite`. `rows` says
[how many rows it can give](decisions/how-many-rows.md), and so which functions
can run it. Neither has a value when the program runs.

### The cache

SQLite's compiled statements are kept with the connection: 32 sets of four,
chosen by a hash of the text. The text is then compared in full, so that a clash
of hashes can't run the wrong statement. A new statement takes the place of the
one in its set that was used longest ago.

A slot is marked while its statement runs, and isn't given out again until
that's over. So a statement can run inside the function that reads its own rows,
and gets a second compiled copy.

A Cinch record can't hold the table, because a linear value such as a connection
only lends out machine words. It's a block of SQLite's memory, reached by
address. [ffi.cinch](../src/sqlite/ffi.cinch) has the two functions that read
and write it.

### Functions that SQLite calls

SQLite calls a function by its address, with a machine word that was given along
with it. All functions of a program have one address, that of a `foreign export`
in `extend`, and the word says which one is meant. It's the address of a cell
from Cinch's runtime that holds the `Function`. The cell counts as a use of the
function until SQLite lets go of it, at the latest when the connection closes.
Another task can take over the connection, so `keep` has the runtime count uses
in a way that threads can share.

`run` reads the arguments with the functions that read a row, because both are
an array of SQLite's values. The rules in `reflect` make it from what the
snapshot says of a function, and `flags` tells SQLite whether the function has
effects.

An aggregate has a state for each group. SQLite sets aside eight bytes for it,
and they hold the address of a cell with the state. For each row, `extend` takes
the state out of its cell and puts the next one in another. Nothing else uses
the state in between, so Cinch can change a list or a map in place. SQLite
always asks for the result in the end, even if a statement stops halfway, and
then the last cell goes.

For a collation, SQLite passes on the word and the two texts. An error can't be
reported there, so `ordered` has a place for every text: one that isn't UTF-8
comes after all others, by its bytes.

A function that gives rows is a virtual table: a set of C functions that SQLite
calls to begin a call, to go on to the next row and to read a column of it. Most
of them only need numbers and addresses, which `virtual` keeps in C's memory.
The rows themselves are in a cell, so `extend` has the three functions that need
them. They begin a call, give a value, and let go of the rows at the end.

The compiler that's written in Cinch has no such cells yet. So
`src/sqlite.cinch` leaves out `extend`, and a program that imports it needs the
other compiler.

### Extensions

An extension has no SQLite of its own. The program that loads it passes a table
with the addresses of SQLite's functions, whose order never changes. So `api`
defines each `sqlite3_…` function as a jump to its place in that table, and the
rest of the library calls them as usual. `extension` gets the connection as an
address, lends it to the author's function as a `Conn`, and adds the functions.

Many functions in Cinch call themselves for each element of a list, so a program
runs on a stack of 1 GiB. The stack of the program that loads an extension often
has 8 MB. So `stack` makes a second one for each thread that calls the
extension. SQLite gets the addresses of functions in `api`, which change to that
stack, call the one that's meant, and change back. If that stack is in use
already, because a function has run a statement that calls another, they stay on
it.

Such changes, and the jumps, can only be written in assembly. There's a form for
each processor and system, and `tools/api.py` makes them all from SQLite's
header. The names in it are hidden from other libraries, so that two extensions
in one program don't call each other's functions.

### Loops

A Cinch function has to be proved to end, or say that it isn't, and a task can't
call one that says so. Reading rows has no bound that the compiler could know.
The loops count down from the largest `I64`, which no statement reaches, and
that makes the proof.

### Migrations

`migrate` first finds out where a database is. Its table `_cinch_migrations`
says what it has run. Without that table, its schema decides: each migration in
the snapshot has a fingerprint of the schema that it leaves. The others run in
one transaction. At the end, and at every later start, the whole schema is
compared with the one in the snapshot.

For that, a schema is a sorted JSON list with a line for each table, column,
key, reference, index and trigger, which one query makes from SQLite's pragmas.
The fingerprint is a hash of this list. If two lists differ, a second query
names the differences.

### Memory

SQLite copies a text or a blob when it's bound, with one exception. With `exec`,
and when `query-one` or `query-opt` runs a statement that writes, it reads a
`Blob` or a `Utf8` of 4 KiB or more where it is. The library keeps such a value
alive until SQLite has let go of it. A program can change its `Bytes` in place,
so this is only done where none of the program's code runs before SQLite has
read the value for the last time. A statement that writes has done that before
it gives its first row, and one that reads may not have.

Going the other way, `text` and `blob` copy, and a view doesn't. The type of a
view keeps it inside the function that reads the row.

## The tool

| module       | what it does                                                                                                  |
| ------------ | ------------------------------------------------------------------------------------------------------------- |
| `source`     | reads the files of statements and the comments in them                                                        |
| `schema`     | asks SQLite about the tables, their columns, keys and indexes                                                 |
| `describe`   | asks SQLite about a statement: whether it writes, its parameters, and the table and column behind each result |
| `tokens`     | tells the words of a statement from its texts and comments, and one statement from the next                   |
| `grammar`    | SQLite's grammar, as tables for a parser                                                                      |
| `parse`      | makes a tree of a statement with that grammar                                                                 |
| `syntax`     | turns that into a tree of expressions, joins and clauses                                                      |
| `possible`   | knows what a value can be, and what a calculation makes of it                                                 |
| `functions`  | knows what SQLite's functions take and give, and those of the program                                         |
| `declared`   | reads the types of the program's functions, and finds what's wrong with the declarations and calls            |
| `stand-ins`  | gives SQLite functions to call in place of the program's                                                      |
| `uses`       | finds views, triggers and foreign keys that fail when something uses them                                     |
| `checks`     | finds what the `CHECK` constraints of a table say of its columns                                              |
| `types`      | gives the columns the program's types, and passes them on by foreign keys                                     |
| `scope`      | finds what a name stands for, and what a condition says of it                                                 |
| `rows`       | knows when conditions leave one row at most                                                                   |
| `infer`      | works out what each expression and query gives, and how many rows                                             |
| `parameters` | works out what each parameter holds                                                                           |
| `results`    | compares what `infer` found with what the file says of a column                                               |
| `names`      | makes the names in Cinch                                                                                      |
| `bindings`   | puts these together, and finds what would have the same name                                                  |
| `migrations` | runs the migrations, and compares them with the schema and with earlier snapshots                             |
| `trial`      | runs a migration on tables with rows, and looks for what's lost                                               |
| `snapshot`   | writes the JSON                                                                                               |
| `main`       | reads the command line and the files                                                                          |

SQLite decides what a statement means, but it doesn't say which types its
results have. For that, `parse` reads the statement with
[SQLite's own grammar](decisions/sqlites-grammar.md), and `syntax` makes a tree
of it that has a type for each kind of part. `infer` goes through the tree with
a `Scope`: the tables that can be named in each place, and what's known of their
columns there, which `checks` has narrowed by the constraints of the tables. It
ends with a `Possible` for each result, which has all the types that the value
can have. If that's one, the column has a type. A `Possible` also carries the
name of [the program's type](decisions/own-types.md), if it has one.
[What a column can hold](decisions/types-of-columns.md) has more about it. On
the way it collects the columns that conditions make equal to something, and
`rows` decides with them and the keys of the tables
[how many rows there can be](decisions/how-many-rows.md).

SQLite still has the last word. It says how many columns there are, and for many
of them which table's column it is. If `infer` has found something else, the
tool takes nothing from it.

`parameters` goes down the same tree, with what each expression is for: the
column that it's stored in, what it's compared with, or what a function takes.
Where that leads to a parameter, it says
[what the parameter holds](decisions/types-of-parameters.md). `infer` then uses
the types of the parameters for the results.

If these rules give no type, the tool reports it and says what to write.
[sql-support.md](sql-support.md) lists the rules.

For migrations it also uses the words of a statement: to find where each one in
a file ends, to compare two of them, and to find the values that a CHECK
constraint allows.

`mise run test:random` tests what the tool says of results. It makes a hundred
thousand random statements, runs each on four small databases, and compares
every value with what the tool found for its column: the type, whether it's
NULL, and the least and the greatest INTEGER. Three columns have a type of the
program, and a column that's said to have one can only give its values. The
number of rows is compared too. One of the databases has extreme values.
Parameters get three sets of values, of the types that the tool finds for them.
A statement that SQLite can read and `parse` can't is a failure there too, and
so is a parameter that `parameters` doesn't see. The statements call functions
of the program as well, which give values made up from their arguments.
