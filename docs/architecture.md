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
| `cache`       | the compiled statements of a connection                              |
| `script`      | running a text of several statements                                 |
| `conn`        | `Conn`, opening, closing and settings                                |
| `statement`   | `Statement`, the functions that run one, and `Cursor`                |
| `table`       | `Table`, and a row's `insert`, `find`, `update` and `delete`         |
| `transaction` | `transaction`, `read-transaction` and `savepoint`                    |
| `backup`      | `backup`                                                             |
| `catalog`     | the facts in a snapshot, as tables that the compiler can query       |
| `reflect`     | the rules that make declarations from those facts                    |

### Statements

Everything that runs is a `Statement access p a`: SQL text, a function that
turns a `p` into the values of the parameters, and one that reads an `a` from a
row. `reflect` makes one from each checked statement, and `dynamic` makes one
from any text. A statement holds no memory of SQLite's, so a program can keep it
as a constant. `query`, `exec` and the others compile the text on first use and
find it in the connection's cache after that.

`access` says which connections it runs on. A statement that only reads is made
for any `access`, and one that writes for `ReadWrite`.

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

### Loops

A Cinch function has to be proved to end, or say that it isn't, and a task can't
call one that says so. Reading rows has no bound that the compiler could know.
The loops count down from the largest `I64`, which no statement reaches, and
that makes the proof.

### Memory

SQLite copies a text or a blob when it's bound, so nothing that it keeps points
into Cinch's memory. Going the other way, `text` and `blob` copy, and a view
doesn't. The type of a view keeps it inside the function that reads the row.

## The tool

| module       | what it does                                                                                                  |
| ------------ | ------------------------------------------------------------------------------------------------------------- |
| `source`     | reads the files of statements and the comments in them                                                        |
| `schema`     | asks SQLite about the tables, their columns, keys and indexes                                                 |
| `describe`   | asks SQLite about a statement: whether it writes, its parameters, and the table and column behind each result |
| `tokens`     | tells the words of a statement from its texts and comments                                                    |
| `parameters` | works out what each parameter holds                                                                           |
| `results`    | works out what each column of the result holds                                                                |
| `names`      | makes the names in Cinch                                                                                      |
| `bindings`   | puts these together, and finds what would have the same name                                                  |
| `snapshot`   | writes the JSON                                                                                               |
| `main`       | reads the command line and the files                                                                          |

SQLite decides what a statement means, and there's no parser of SQL in the tool.
It looks at the words of a statement for two questions that SQLite doesn't
answer:

- **Can a column be NULL here, although its table says `NOT NULL`?** `results`
  says that it can't only if the rows come straight from tables, without an
  outer join and without an aggregate over all rows.
- **Which column does a parameter belong to?** `parameters` only answers if the
  two stand beside each other.

If neither SQLite nor these rules give a type, the tool reports it and says what
to write. [sql-support.md](sql-support.md) lists the rules.

`mise run test:random` tests the first of these rules. It makes a hundred
thousand random statements, runs each on three small databases, and compares
every value with what the tool found for its column.
