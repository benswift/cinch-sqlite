# Architecture

The project consists of a library of Cinch modules in `src`, and a tool,
`cinch-sqlite`, in `checker`. The tool is also written in Cinch, with the
library. Information about a schema and its statements is passed to the compiler
in a JSON file, the snapshot:

1. The schema files are run on an empty in-memory database, the tables are read
   from SQLite, and each statement is compiled there.
2. The types of parameters and columns are inferred, names for Cinch are chosen,
   and both are written to the snapshot.
3. The snapshot is declared in a module, as in
   `snapshot people = "people.json"`. The file is read by the compiler, and
   types and values are generated from it with the rules in `sqlite/reflect`.

So no database is required to compile a program, and a change to the schema is
visible in the diff of the snapshot.

## The library

The parts for use in programs are exported from `src/sqlite.cinch`. Each module
only depends on those above it:

| module        | contents                                                                       |
| ------------- | ------------------------------------------------------------------------------ |
| `ffi`         | SQLite's C functions, and the few memory accesses required for them            |
| `error`       | `Error`, and creating one from the error information in SQLite                 |
| `value`       | `Value`, with a constructor for each of SQLite's five storage classes          |
| `row`         | `Row`, the functions for reading a column, and views of strings and blobs      |
| `time`        | dates and times in the format of SQLite's own functions                        |
| `stored`      | `Stored`, the conversion between a type and its storage class, and deriving it |
| `function`    | `Function`: reading the arguments of a call from SQL and returning a result    |
| `cache`       | the compiled statements of a connection                                        |
| `script`      | running several statements from one string                                     |
| `conn`        | `Conn`: opening, closing and settings                                          |
| `keep`        | storing references to Cinch values in C memory                                 |
| `virtual`     | the callbacks for reading the rows of a table-valued function                  |
| `extend`      | `add-functions`, for adding functions to a connection                          |
| `statement`   | `Statement`, the functions for running one, and `Cursor`                       |
| `table`       | `Table`, and `insert`, `find`, `update` and `delete` for a single row          |
| `transaction` | `transaction`, `read-transaction` and `savepoint`                              |
| `backup`      | `backup`                                                                       |
| `migration`   | `Migration`, `migrate`, and reading the schema of a database                   |
| `catalog`     | the facts in a snapshot, as tables that can be queried at compile time         |
| `reflect`     | the rules for generating declarations from those facts                         |

### Statements

Apart from scripts and pragmas, everything that's run is a
`Statement access rows p a`: the SQL as a string, a function that converts a `p`
to the values of the parameters, and one that reads an `a` from a row. For
checked statements, it's generated with the rules in `reflect`, and `dynamic`
returns one for any string. A statement doesn't contain any memory that belongs
to SQLite, so it can be a constant. The SQL is compiled on first use, in
functions such as `query` and `exec`. After that, the compiled statement is
found in the cache of the connection.

`access` is the kind of connection on which a statement can be run: any
connection for one that only reads, and a `ReadWrite` connection for one that
writes. `rows` is [the number of rows](decisions/how-many-rows.md) that can be
returned. The functions that can be used to run the statement depend on it.
There are no values of these types at run time.

### The cache

Compiled statements are stored with the connection, in 32 sets of four that are
selected by a hash of the SQL. The SQL is then compared up to the end of the
statement, so a hash collision can't lead to the wrong one. The least recently
used statement in a set is replaced by a new one.

A slot is marked as in use while its statement is running, and isn't used for
another call in the meantime. So a statement can also be run in the function for
reading its own rows, with a second compiled copy.

The names of the columns are compared with those in the program once after a
statement is compiled. When a table has changed, the statement is compiled again
by SQLite, during its next run. So a slot contains how often this had happened
when the names were found to be right, and they're compared again if the number
has changed.

The table of these slots can't be a part of a Cinch record, because only machine
words can be borrowed from a linear value such as a connection. It's a block of
memory allocated by SQLite that's accessed by its address. The two functions for
reading and writing it are in [ffi.cinch](../src/sqlite/ffi.cinch). There's a
[proof](../tests/proofs/cache.cinch) that every slot is inside the block.

### Functions called by SQLite

In SQLite, a function is registered as an address together with a machine word,
which is passed to every call. The address is the same for all functions of a
program, that of a `foreign export` in `extend`, and they're distinguished by
the word. It's the address of a cell from Cinch's runtime that contains the
callback for the `Function`. The cell is a reference to the callback until it's
released by SQLite, at the latest when the connection is closed. A connection
can be moved to another task, so the references to the cell and the callback are
counted atomically (`keep`). The word has no type, so a `foreign export` has to
use the cell with the same type as in the function that created it.

The arguments are read in `run` with the same functions as the columns of a row,
because both are arrays of SQLite values. `run` is generated with the rules in
`reflect` from the declaration in the snapshot. Whether the function has effects
is passed to SQLite with `flags`.

An aggregate has a state for each group. Eight bytes are allocated for it by
SQLite, for the address of a cell with the state. For each row, the state is
taken out of its cell, and the next one is stored in a new cell. There's no
other reference to the state in between, so a list or a map can be changed in
place. The function for the result is always called at the end, even if a
statement is stopped halfway, and the last cell is released there.

A collation is called with the word and the two strings. Errors can't be
reported there, so every string has a place in the order: strings that aren't
valid UTF-8 come after all others, ordered by their bytes (`ordered`).

A table-valued function is a virtual table: a set of C functions for starting a
call, moving to the next row and reading a column. For most of them, only
numbers and addresses are required, which are stored in C memory (`virtual`).
The rows themselves are in a cell, so the three functions in which they're used
are in `extend`: for starting a call, for returning a value, and for releasing
the rows at the end.

The references to a cell are counted with functions of Cinch's runtime, which
can't be called yet with the compiler that's written in Cinch. So `extend` isn't
exported from `src/sqlite.cinch`, and a program that imports it has to be built
with the other compiler.

### Extensions

SQLite isn't a part of an extension. When an extension is loaded, it's passed a
table with the addresses of the SQLite functions in the program, whose order
never changes. So in `api`, each `sqlite3_…` function is defined as a jump to
the address in that table, and can be called as usual in the rest of the
library. In `extension`, the address of the connection is wrapped in a `Conn`,
which is passed to the author's function as a borrow, and the functions are
added.

Many functions in Cinch are recursive over the elements of a list, so a program
runs on a stack of 1 GiB. In a program that loads an extension, the stack often
has 8 MB. So a second one is allocated for each thread in which the extension is
called (`stack`). The functions that are registered with SQLite are in `api`.
There, the stack is switched before and after the call of the actual function.
It isn't switched if the second stack is already in use, because a function has
run a statement in which another one is called.

The jumps, and the code that switches the stack, can only be written in
assembly. There's a version for each processor and system, and all of them are
generated from SQLite's header with `tools/api.py`. Their symbols are hidden
from other libraries, so that the functions of two extensions in the same
program can't be mixed up.

### Loops

A function in Cinch has to be proved to terminate or be marked as one that may
not, and a function with that mark can't be called in a task. For reading rows,
no limit is known at compile time. The loops have a counter that starts at the
largest `I64` and is decremented for each row, which is enough for the proof. No
statement returns that many rows.

### Migrations

In `migrate`, the version of a database is determined first. The migrations that
were run are recorded in the table `_cinch_migrations`. If this table doesn't
exist, the version is found by the schema: for each migration in the snapshot,
there's a fingerprint of the schema after it. The remaining migrations are run
in one transaction. After that, and in every later call, the complete schema is
compared with the one in the snapshot.

For this comparison, a schema is a sorted JSON list with a line for each table,
column, key, reference, index and trigger, which is created from SQLite's
pragmas with a single query. The fingerprint is a hash of this list. If two
lists differ, the differences are found with a second query.

### Memory

Strings and blobs are copied by SQLite when they're bound, with one exception.
In `exec`, and in `query-one` and `query-opt` for statements that write, a
`Blob` or a `Utf8` of 4 KiB or more isn't copied. The value is kept alive until
it's no longer used by SQLite. `Bytes` can be changed in place, so this is only
done where none of the program's code can run before the value has been read for
the last time. For a statement that writes, that's before its first row is
returned. For one that reads, it can be later.

In the other direction, `text` and `blob` return copies, and a view is the
memory itself. Because of its type, a view can't be used outside the function
that reads the row.

## The checker

| module       | purpose                                                                                                                       |
| ------------ | ----------------------------------------------------------------------------------------------------------------------------- |
| `source`     | reading the files with statements, and the comments in them                                                                   |
| `schema`     | reading the tables, their columns, keys and indexes from SQLite                                                               |
| `describe`   | reading the properties of a statement from SQLite: whether it writes, its parameters, and the table and column of each result |
| `tokens`     | splitting SQL into tokens, and a file into statements                                                                         |
| `grammar`    | SQLite's grammar, as tables for a parser                                                                                      |
| `parse`      | parsing a statement with that grammar                                                                                         |
| `syntax`     | converting the result to a tree of expressions, joins and clauses                                                             |
| `possible`   | the possible values of an expression, and the results of operators                                                            |
| `functions`  | the arguments and results of SQLite's functions, and of the program's                                                         |
| `declared`   | reading the types of application-defined functions, and finding mistakes in the declarations and calls                        |
| `stand-ins`  | stand-ins for the application-defined functions, for use in SQLite                                                            |
| `uses`       | finding views, triggers and foreign keys that fail when they're used                                                          |
| `checks`     | deriving facts about the columns of a table from its `CHECK` constraints                                                      |
| `types`      | custom types of columns, also for foreign keys                                                                                |
| `scope`      | resolving names, and the facts that follow from a condition                                                                   |
| `rows`       | recognising conditions with which at most one row is left                                                                     |
| `infer`      | inferring the types of expressions and queries, and the number of rows                                                        |
| `parameters` | inferring the types of parameters                                                                                             |
| `results`    | comparing the results of `infer` with the declared types of columns                                                           |
| `names`      | choosing names for Cinch                                                                                                      |
| `bindings`   | combining the results of the modules above, and finding names that would be the same                                          |
| `migrations` | running the migrations, and comparing them with the schema and with earlier snapshots                                         |
| `trial`      | running a migration on tables with rows, and searching for lost data                                                          |
| `snapshot`   | writing the JSON                                                                                                              |
| `loops`      | running something with effects for each element of a list                                                                     |
| `main`       | reading the command line and the files                                                                                        |

The meaning of a statement is determined by SQLite, but the types of its results
aren't available there. To infer them, the statement is parsed with
[SQLite's own grammar](decisions/sqlites-grammar.md) in `parse`, and the result
is converted in `syntax` to a tree with a type for each kind of node. The tree
is then traversed in `infer` with a `Scope`: the tables that can be named in
each place, and what's known about their columns there, including the facts from
`CHECK` constraints. The result for each column is a `Possible`, the set of all
types that its values can have. If there's only one, it's the type of the
column. A `Possible` can also contain the name of a
[custom type](decisions/own-types.md). It's described in more detail in
[Types of columns](decisions/types-of-columns.md). The columns that have to be
equal to something because of a condition are collected at the same time, and
[the number of rows](decisions/how-many-rows.md) is determined in `rows` from
these and from the keys of the tables.

The result is then checked with SQLite, where the number of columns is known,
and for many of them also the table and column of origin. If the number of
columns is different, nothing from `infer` is used. If the origin of a column is
different, the type of this column is unknown.

In `parameters`, the same tree is traversed together with the purpose of each
expression: the column in which it's stored, the value that it's compared with,
or the type of a function's argument.
[The type of a parameter](decisions/types-of-parameters.md) follows from its
purpose, and is then used in `infer` for the types of the results.

If no type can be inferred, it's an error, with the declaration to add in the
message. The rules are listed in [SQL support](sql-support.md).

For migrations, the tokens of the SQL are used as well: to find the end of each
statement in a file, to compare two statements, and to find the values that are
allowed by a `CHECK` constraint.

The inferred types of results are tested with `mise run test:random`. A hundred
thousand random statements are generated, each of them is run on four small
databases, and every value is compared with what was inferred for its column:
the type, whether it can be `NULL`, and the smallest and largest `INTEGER`. The
number of rows is compared too. One of the databases contains extreme values.
Three columns have a custom type, and only values of this type are allowed in a
result column that has it. The statements are run with three sets of parameters,
with values of the inferred types. The test also fails if a statement is valid
in SQLite and can't be parsed in `parse`, or if a parameter isn't found in
`parameters`. Application-defined functions are also called in the statements,
with results that are made up from the arguments.
