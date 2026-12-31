#!/bin/sh
# Run the compiler with the setting that's required for every build here. After one of the
# optimiser's passes, a function in a record can be called with the wrong layout, and a statement is
# such a record. This is fixed in https://github.com/iand675/cinch/pull/400.
# workaround: closure-with-old-layout
set -eu
exec cinch "$@" --no-specialise-arguments
