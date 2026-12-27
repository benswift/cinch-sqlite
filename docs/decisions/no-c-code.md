# No C code

SQLite's functions are called from Cinch, and the library has no C of its own.

A Cinch package can't carry C sources, so every program that used such a library
would have to compile and link them itself.

What it costs: a few reads and writes of memory are inline LLVM in
[ffi.cinch](../../src/sqlite/ffi.cinch). SQLite also has to call Cinch, for
[functions of the program](functions-in-cinch.md). `foreign export` gives a
Cinch function a C symbol, and a few lines of assembly make a table of their
addresses, in a form for each processor and system. C would do that with an `&`.
Extensions need more of it, for SQLite's functions and for a second stack, which
[tools/api.py](../../tools/api.py) writes. In C, a header of SQLite's does the
first, and the second takes assembly too.
