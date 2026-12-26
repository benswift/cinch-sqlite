#!/bin/sh
# Run the compiler with the setting that every build here needs. One of its optimiser's passes
# can call a function that a record holds with the wrong layout, and a statement is such a
# record. https://github.com/iand675/cinch/pull/400 fixes it.
# workaround: closure-with-old-layout
set -eu
exec cinch "$@" --no-specialise-arguments
