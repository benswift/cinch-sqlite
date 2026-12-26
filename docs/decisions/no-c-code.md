# No C code

SQLite's functions are called from Cinch, and the library has no C of its own.

A Cinch package can't carry C sources, so every program that used such a library
would have to compile and link them itself.

What it costs: a few reads and writes of memory are inline LLVM in
[ffi.cinch](../../src/sqlite/ffi.cinch). SQL functions of a program's own and a
progress handler need SQLite to call Cinch. `foreign export` gives a Cinch function
a C symbol, which may be enough for that, and hasn't been tried yet.
