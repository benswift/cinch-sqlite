#!/bin/sh
# Build and run each example in a project of its own, with the library as a package. Its
# package.toml contains the lines from the README. If an example is also an extension, it's loaded
# too.
set -eu
cd "$(dirname "$0")/.."

shell=$PWD/.work/sqlite3
root=$(mktemp -d "${TMPDIR:-/tmp}/cinch-sqlite.XXXXXX")
trap 'rm -rf "$root"' EXIT
trap 'exit 1' INT TERM

suffix=.so
[ "$(uname -s)" != Darwin ] || suffix=.dylib

# For systems without SQLite's development files
ar rcs "$root/libsqlite3.a" .work/sqlite3.o
export LIBRARY_PATH="$root"

for example in examples/*/; do
    name=$(basename "$example")
    project=$root/$name
    mkdir "$project"
    # Some modules are shared with this one, as explained in its main.cinch
    [ "$name" != related ] || cp examples/vectors/files.cinch examples/vectors/letters.cinch examples/vectors/pieces.cinch "$project"
    cp "$example"*.cinch "$example"*.json "$project"
    [ ! -d "${example}model" ] || cp -R "${example}model" "$project"
    {
        printf 'schema = 2\nname = "example/%s"\nversion = "0.1.0"\n' "$name"
        (cd "$project" && printf 'modules = [%s]\n\n' "$(printf '{ path = "%s" }, ' ./*.cinch | sed 's|\./||g; s/, $//')")
        # shellcheck disable=SC2016
        sed -n '/^```toml$/,/^```$/ { /^```/! p; }' README.md | sed "s|\.\./cinch-sqlite|$PWD|"
    } >"$project/package.toml"
    (cd "$project" && cinch build main.cinch --no-specialise-arguments -o program && ./program >said)
    diff "${example}output.txt" "$project/said"
    echo "ok $example as a project that depends on the package"
    [ -f "$project/extension.cinch" ] || continue
    (cd "$project" && cinch build extension.cinch --shared --no-specialise-arguments -o "$name$suffix" && "$shell" :memory: ".load ./$name")
    echo "ok ${example}extension.cinch in that project"
done
