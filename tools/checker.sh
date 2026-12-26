#!/bin/sh
# Test cinch-sqlite itself: what it says of files with mistakes, and what --check and --dump
# do. With --write, take what it says now to be right.
set -eu
cd "$(dirname "$0")/.."

tool=$PWD/.work/cinch-sqlite
tests=tests/checker
folder=$(mktemp -d "${TMPDIR:-/tmp}/cinch-sqlite.XXXXXX")
trap 'rm -rf "$folder"' EXIT
trap 'exit 1' INT TERM
failed=0

# Run the tool, and compare all that it says and its exit code with a file
says() {
    expected=$tests/$1
    shift
    code=0
    "$tool" "$@" >"$folder/said" 2>&1 || code=$?
    echo "exit $code" >>"$folder/said"
    if [ -n "${write:-}" ]; then
        cp "$folder/said" "$expected"
    elif diff -u "$expected" "$folder/said" >"$folder/difference"; then
        echo "ok $expected"
    else
        echo "FAILED $expected"
        cat "$folder/difference"
        failed=1
    fi
}

is() {
    if [ "$2" = "$3" ]; then
        echo "ok $1"
    else
        printf 'FAILED %s: expected "%s", got "%s"\n' "$1" "$2" "$3"
        failed=1
    fi
}

[ "${1:-}" != --write ] || write=yes

says mistakes.txt "$folder/none.json" --schema $tests/schema.sql --statements $tests/mistakes.sql
says broken-schema.txt "$folder/none.json" --schema $tests/schema.sql $tests/broken-schema.sql
says missing-files.txt "$folder/none.json" --schema $tests/none.sql --statements $tests
says usage.txt --statements $tests/mistakes.sql
says usage.txt "$folder/none.json" --statements $tests/mistakes.sql
says help.txt --help
says help.txt -h
is "no snapshot of files with mistakes" "" "$(ls "$folder"/*.json 2>/dev/null || true)"

# A snapshot, then a change to the schema that it doesn't have
cat $tests/schema.sql >"$folder/schema.sql"
echo '-- name: names
SELECT name FROM person;' >"$folder/statements.sql"
cd "$folder"
write() {
    code=0
    "$tool" people.json --schema schema.sql --statements statements.sql "$@" 2>&1 || code=$?
    echo "exit $code"
}
is "writing a snapshot" "exit 0" "$(write)"
is "an up-to-date snapshot" "exit 0" "$(write --check)"
sed -i.new 's/"sqlite_version":"[^"]*"/"sqlite_version":"3.1.4"/' people.json
is "a snapshot from another SQLite" "people.json: it's from another version of SQLite. This is VERSION. Compare with the same version, or run the same command without --check
exit 1" "$(write --check | sed 's/This is [0-9.]*\. /This is VERSION. /')"
mv people.json.new people.json
echo 'CREATE TABLE more (id INTEGER PRIMARY KEY) STRICT;' >>schema.sql
is "a stale snapshot" "people.json: it's out of date. Run the same command without --check
exit 1" "$(write --check)"
is "a missing snapshot" "none.json: there's no such file
exit 1" "$(code=0; "$tool" none.json --schema schema.sql --check 2>&1 || code=$?; echo "exit $code")"

exit "$failed"
