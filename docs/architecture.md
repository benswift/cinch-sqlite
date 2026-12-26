# Architecture

The library is a set of modules in `src/sqlite`, and `src/sqlite.cinch` exports
the parts that programs use. Each depends only on those above it:

| module        | what it has                                                         |
| ------------- | ------------------------------------------------------------------- |
| `ffi`         | SQLite's C functions, and the few memory accesses that they need    |
| `error`       | `Error`, and how to make one from what SQLite says                  |
| `value`       | `Value`, one of SQLite's five storage classes                       |
| `row`         | `Row`, the functions that read a column, and views of text and blobs |
| `cache`       | the compiled statements of a connection                             |
| `conn`        | `Conn`, opening, closing and settings                               |
| `statement`   | `Statement`, the functions that run one, and `Cursor`               |
| `transaction` | `transaction`, `read-transaction` and `savepoint`                   |
| `backup`      | `backup`                                                            |

## Statements

Everything that runs is a `Statement access p a`: SQL text, a function that turns
a `p` into the values of the parameters, and one that reads an `a` from a row. It
holds no memory of SQLite's, so a program can keep one as a constant. `query`,
`exec` and the others compile the text on first use and find it in the
connection's cache after that.

`access` says which connections it runs on. A statement that only reads is made
for any `access`, and one that writes for `ReadWrite`.

## The cache

SQLite's compiled statements are kept with the connection: 32 sets of four, chosen
by a hash of the text. The text is then compared in full, so that a clash of hashes
can't run the wrong statement. A new statement takes the place of the one in its
set that was used longest ago.

A slot is marked while its statement runs, and isn't given out again until that's
over. So a statement can run inside the function that reads its own rows, and gets
a second compiled copy.

A Cinch record can't hold the table, because a linear value such as a connection
only lends out machine words. It's a block of SQLite's memory, reached by address.
[ffi.cinch](../src/sqlite/ffi.cinch) has the two functions that read and write it.

## Loops

A Cinch function has to be proved to end, or say that it isn't, and a task can't
call one that says so. Reading rows has no bound that the compiler could know.
The loops count down from the largest `I64`, which no statement reaches, and that
makes the proof.

## Memory

SQLite copies a text or a blob when it's bound, so nothing that it keeps points
into Cinch's memory. Going the other way, `text` and `blob` copy, and a view
doesn't. The type of a view keeps it inside the function that reads the row.
