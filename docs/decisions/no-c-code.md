# No C code

SQLite's functions are called from Cinch, and there's no C code in the library.

A Cinch package can't contain C sources, so they would have to be compiled and
linked separately in every program that uses the library.

The disadvantage is that a few memory accesses are written in inline LLVM, in
[ffi.cinch](../../src/sqlite/ffi.cinch). For
[application-defined functions](functions-in-cinch.md), functions in Cinch also
have to be called by SQLite. With `foreign export`, a Cinch function has a C
symbol, and the table with the addresses of these functions is written in a few
lines of assembly, with a version for each processor and system. In C, an `&`
would be enough. More assembly is required for extensions, for calling SQLite's
functions and for a second stack, and it's generated with
[tools/api.py](../../tools/api.py). In C, the first is done by one of SQLite's
header files, and the second requires assembly too.
