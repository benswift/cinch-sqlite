#!/bin/sh
# Build everything that's required for the project in .work, without root: the pinned Cinch
# compiler, and SQLite, whose source is downloaded with mise.
set -eu
cd "$(dirname "$0")/.."

mkdir -p .work

# The command `clang` is required for Cinch, and conda-forge's package only contains `clang-21`.
# macOS has its own.
if [ "$(uname -s)" = Linux ]; then
    mkdir -p .work/bin
    ln -sfn "$(mise where conda:clang-21)/bin/clang-21" .work/bin/clang
fi

# With the column metadata, the table of a result column is known in the checker. This option isn't
# required for programs that only use the library.
sqlite=$(mise where http:sqlite)
options="-DSQLITE_ENABLE_COLUMN_METADATA -DSQLITE_ENABLE_FTS5 -DSQLITE_DQS=0
    -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_THREADSAFE=2"
built="$sqlite $(cksum <tools/setup.sh)"
if [ "$(cat .work/sqlite-stamp 2>/dev/null || true)" != "$built" ]; then
    # shellcheck disable=SC2086
    clang -O2 $options -DSQLITE_DEFAULT_MEMSTATUS=0 -c "$sqlite/sqlite3.c" -o .work/sqlite3.o
    # For the memory tests, a build in which the program is ended by a wrong call
    # shellcheck disable=SC2086
    clang -O1 -g $options -DSQLITE_DEBUG -DSQLITE_ENABLE_API_ARMOR \
        -c "$sqlite/sqlite3.c" -o .work/sqlite3-checked.o
    # The shell, in which the extensions of the tests are loaded. The shell of macOS can't load any.
    clang -O0 "$sqlite/shell.c" "$sqlite/sqlite3.c" -lm -o .work/sqlite3
    printf '%s\n' "$built" >.work/sqlite-stamp
fi

# On a computer with several projects, the compilers of a revision can be stored in one folder for
# all of them, which must not be changed. If there's no such folder, the compiler is built here.
revision=$(cat tools/cinch-revision)
shared=$HOME/.cache/cinch-toolchains/$(printf %.12s "$revision")
if [ -e "$shared/build/ready" ]; then
    # If this is a folder, the link would be created inside of it.
    [ -L .work/cinch ] || rm -rf .work/cinch
    ln -sfn "$shared" .work/cinch
    # Stage 3's links need lld, and this Clang uses it.
    lld=${shared%/*}/llvm/lto/clang
    [ ! -x "$lld" ] || ln -sfn "$lld" .work/bin/clang
    exit
fi
[ ! -L .work/cinch ] || rm .work/cinch
if [ ! -d .work/cinch/.git ]; then
    git init -q .work/cinch
fi
if [ "$(git -C .work/cinch rev-parse -q --verify HEAD || true)" != "$revision" ]; then
    git -C .work/cinch fetch -q --depth=1 https://github.com/iand675/cinch.git "$revision"
    git -C .work/cinch checkout -q --detach FETCH_HEAD
fi

seed=.work/cinch/seed
stamp=$seed/target/release/setup-stamp
runtime=$seed/runtime/target/release/libcinchruntime.a
wanted="$revision $(rustc --version)"
if [ "$(cat "$stamp" 2>/dev/null || true)" = "$wanted" ]; then
    # The runtime is built again by the compiler if a source file is newer, and a restored cache is
    # older than a new checkout.
    if [ -f "$runtime" ]; then
        touch "$runtime"
    fi
else
    # In the seed's own Cargo configuration, only one job is allowed. Set CARGO_BUILD_JOBS to limit
    # the build on a shared computer.
    cargo build --release --locked -j "${CARGO_BUILD_JOBS:-$(getconf _NPROCESSORS_ONLN)}" \
        --manifest-path "$seed/Cargo.toml" --bin cinch
    printf '%s\n' "$wanted" >"$stamp"
fi
