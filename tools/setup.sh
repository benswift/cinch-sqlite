#!/bin/sh
# Build everything the project needs under .work, without root: the pinned Cinch compiler,
# SQLite, whose source mise has fetched, and on Linux Clang 21.
set -eu
cd "$(dirname "$0")/.."

mkdir -p .work

llvm=.work/llvm/usr/lib/llvm-21/bin
if [ "$(uname -s)" = Linux ] && [ ! -x /usr/lib/llvm-21/bin/clang ] && [ ! -x "$llvm/clang" ]; then
    rm -rf .work/llvm
    mkdir -p .work/llvm/debs
    (cd .work/llvm/debs && apt-get download clang-21 libclang-cpp21 libclang-common-21-dev libllvm21)
    for package in .work/llvm/debs/*.deb; do
        dpkg-deb -x "$package" .work/llvm
    done
    rm -r .work/llvm/debs
    # Its programs look for their libraries here, and the packages leave this one out.
    (cd .work/llvm/usr/lib/llvm-21/lib && ln -s ../../*-linux-gnu/libLLVM.so.21.1 .)
fi
if [ -x "$llvm/clang" ] && ! "$llvm/clang" --version >/dev/null; then
    echo "Clang needs libraries that this system doesn't have: libedit2, libffi8 and libxml2-16." >&2
    exit 1
fi

# The column metadata tells the query checker which table a result column comes from.
# Programs that only use the library don't need that option.
sqlite=$(mise where http:sqlite)
options="-DSQLITE_ENABLE_COLUMN_METADATA -DSQLITE_ENABLE_FTS5 -DSQLITE_DQS=0
    -DSQLITE_OMIT_LOAD_EXTENSION -DSQLITE_THREADSAFE=2"
built="$sqlite $(cksum <tools/setup.sh)"
if [ "$(cat .work/sqlite-stamp 2>/dev/null || true)" != "$built" ]; then
    # shellcheck disable=SC2086
    clang -O2 $options -DSQLITE_DEFAULT_MEMSTATUS=0 -c "$sqlite/sqlite3.c" -o .work/sqlite3.o
    # One that stops the program when it's called wrongly, for the memory tests
    # shellcheck disable=SC2086
    clang -O1 -g $options -DSQLITE_DEBUG -DSQLITE_ENABLE_API_ARMOR \
        -c "$sqlite/sqlite3.c" -o .work/sqlite3-checked.o
    # The shell, which loads the extensions of the tests. On macOS the system's can't.
    clang -O0 "$sqlite/shell.c" "$sqlite/sqlite3.c" -lm -o .work/sqlite3
    printf '%s\n' "$built" >.work/sqlite-stamp
fi

# A machine with several projects can keep the compilers of a revision in one place for all of
# them. Without that, build one here. Nothing may write to the shared folder.
revision=$(cat tools/cinch-revision)
shared=$HOME/.cache/cinch-toolchains/$(printf %.12s "$revision")
if [ -e "$shared/build/ready" ]; then
    # `ln` would put the link into a folder.
    [ -L .work/cinch ] || rm -rf .work/cinch
    ln -sfn "$shared" .work/cinch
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
    # The compiler rebuilds its runtime when a source file is newer, and a restored cache is
    # older than a fresh checkout.
    if [ -f "$runtime" ]; then
        touch "$runtime"
    fi
else
    # The seed's own Cargo configuration allows one job. CARGO_BUILD_JOBS limits the build
    # on a shared machine.
    cargo build --release --locked -j "${CARGO_BUILD_JOBS:-$(getconf _NPROCESSORS_ONLN)}" \
        --manifest-path "$seed/Cargo.toml" --bin cinch
    printf '%s\n' "$wanted" >"$stamp"
fi
