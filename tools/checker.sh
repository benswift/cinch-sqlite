#!/bin/sh
# Test cinch-sqlite itself: the messages for files with errors, and the options. With --write, the
# current output is stored as the expected one. Set TOOL to test another build.
set -eu
cd "$(dirname "$0")/.."

tool=${TOOL:-$PWD/.work/cinch-sqlite}
tests=tests/checker
folder=$(mktemp -d "${TMPDIR:-/tmp}/cinch-sqlite.XXXXXX")
trap 'rm -rf "$folder"' EXIT
trap 'exit 1' INT TERM
failed=0

# Run cinch-sqlite, and compare the complete output and the exit code with a file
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
says types.txt "$folder/none.json" --schema $tests/types-schema.sql --statements $tests/types.sql
says functions.txt "$folder/none.json" --schema $tests/functions-schema.sql --statements $tests/functions.sql
says declared.txt "$folder/none.json" --schema $tests/functions-schema.sql --statements $tests/declared.sql
says undeclared.txt "$folder/none.json" --schema $tests/functions-schema.sql --statements $tests/undeclared.sql
says effects.txt "$folder/none.json" --schema $tests/effects-schema.sql --statements $tests/functions.sql
says groups.txt "$folder/none.json" --schema $tests/groups-schema.sql --statements $tests/groups.sql
says orders.txt "$folder/none.json" --schema $tests/orders-schema.sql --statements $tests/orders.sql
says no-order.txt "$folder/none.json" --schema $tests/orders-schema.sql
says views.txt "$folder/none.json" --schema $tests/views-schema.sql
says uses.txt "$folder/none.json" --schema $tests/uses-schema.sql
says broken-schema.txt "$folder/none.json" --schema $tests/schema.sql $tests/broken-schema.sql
says missing-files.txt "$folder/none.json" --schema $tests/none.sql --statements $tests
for kind in names numbers words sql references keyless different; do
    says migrations/$kind.txt "$folder/none.json" --schema $tests/migrations/schema.sql \
        --migrations $tests/migrations/$kind/*.sql
done
says migrations/rows.txt "$folder/none.json" --schema $tests/migrations/rows.sql \
    --migrations $tests/migrations/rows/*.sql
says migrations/functions.txt "$folder/none.json" --schema $tests/migrations/functions-schema.sql \
    --migrations $tests/migrations/functions/*.sql --statements $tests/migrations/functions.sql
says usage.txt --statements $tests/mistakes.sql
says usage.txt "$folder/none.json" --check
says usage.txt "$folder/none.json" --migrations $tests/migrations/right/*.sql --statements $tests/mistakes.sql
says no-schema.txt "$folder/none.json" --statements $tests/extension.sql
says help.txt --help
says help.txt -h
is "no snapshot of files with mistakes" "" "$(ls "$folder"/*.json 2>/dev/null || true)"

# A snapshot, then a change to the schema that isn't in it
cat $tests/schema.sql >"$folder/schema.sql"
cp -R $tests/migrations/right "$folder/migrated"
cp $tests/migrations/schema.sql "$folder/migrated/schema.sql"
cp -R $tests/migrations/called "$folder/called"
cp $tests/migrations/called-schema.sql "$folder/called/schema.sql"
cp $tests/migrations/called.sql "$folder/called/statements.sql"
cp -R $tests/migrations/sorted "$folder/sorted"
cp $tests/migrations/sorted-schema.sql "$folder/sorted/schema.sql"
cp $tests/migrations/sorted.sql "$folder/sorted/statements.sql"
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
is "a snapshot from another SQLite" "people.json: the snapshot was written with another version of SQLite. This is VERSION. Use the same version, or run the command again without --check
exit 1" "$(write --check | sed 's/This is [0-9.]*\. /This is VERSION. /')"
mv people.json.new people.json
echo 'CREATE TABLE more (id INTEGER PRIMARY KEY) STRICT;' >>schema.sql
is "a stale snapshot" "people.json: the snapshot is out of date. Run the command again without --check
exit 1" "$(write --check)"
is "a missing snapshot" "none.json: there's no such file
exit 1" "$(code=0; "$tool" none.json --schema schema.sql --check 2>&1 || code=$?; echo "exit $code")"

# Migrations, and then changes to those in the snapshot
cd migrated
migrated() {
    code=0
    "$tool" people.json --schema schema.sql --migrations 000*.sql "$@" 2>&1 || code=$?
    echo "exit $code"
}
is "migrations that result in the schema" "exit 0" "$(migrated)"
is "their snapshot" "exit 0" "$(migrated --check)"
cp people.json released.json

# A database of an older program without migrations
python3=$(uv python find --no-project)
"$python3" - old.sqlite 0001-first.sql <<'END'
import sqlite3
import sys

db = sqlite3.connect(sys.argv[1])
db.executescript(open(sys.argv[2]).read())
db.execute("INSERT INTO person VALUES (1, 'Ada')")
db.commit()
END
try_on() {
    code=0
    "$tool" "$1" --try "$2" 2>&1 || code=$?
    echo "exit $code"
}
is "a database with a dump" "$(cat 0001-first.sql)" "$("$tool" --dump old.sqlite)"
is "the missing migrations of an old database" "0001-first has run
0002-ages would run
0003-others would run
exit 0" "$(try_on people.json old.sqlite)"
is "the same again, because they were only run on the copy" "0001-first has run
0002-ages would run" "$(try_on people.json old.sqlite | sed -n 1,2p)"
"$python3" -c 'import sqlite3; sqlite3.connect("checked.sqlite").execute("CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT NOT NULL CHECK (length(name) > 1)) STRICT")'
is "a constraint that isn't in the migrations" "0001-first has run
0002-ages would run
0003-others would run
the SQL of person differs: \"NOT NULL CHECK (length(name\" in the database, and \"NOT NULL, age INTEGER CHECK (\" in the migrations
exit 0" "$(try_on people.json checked.sqlite)"
is "a snapshot without migrations" "old.sqlite: there are no migrations in the snapshot
exit 1" "$(try_on ../people.json old.sqlite)"
"$python3" -c 'import sqlite3; sqlite3.connect("strange.sqlite").execute("CREATE TABLE other (i)")'
is "a database of another program" "strange.sqlite: there is no record of migrations in the database, and its tables aren't the result of any of this program's migrations
exit 1" "$(try_on people.json strange.sqlite)"
is "no database" "none.sqlite: unable to open database file: No such file or directory
exit 1" "$(try_on people.json none.sqlite)"

# In the copy of this one, stand-ins are required for the functions that are called in a migration
cd ../called
"$python3" - visits.sqlite 0001-first.sql <<'END'
import sqlite3
import sys

db = sqlite3.connect(sys.argv[1])
db.executescript(open(sys.argv[2]).read())
db.execute("INSERT INTO visit VALUES (1, 'here', 2.5), (2, 'there', 1.5), (3, 'here', 4)")
db.commit()
END
is "a snapshot with functions" "" \
    "$("$tool" visits.json --schema schema.sql --migrations 000*.sql --statements statements.sql 2>&1)"
is "a migration in which they are called" "0001-first has run
0002-usual would run
exit 0" "$(try_on visits.json visits.sqlite)"

# The rows of this one are sorted by the program's collation, and the stand-in in the copy is an
# order by bytes
cd ../sorted
"$python3" - releases.sqlite 0001-first.sql <<'END'
import sqlite3
import sys


def by_number(one, other):
    parts = [[int(part) for part in text.split(".")] for text in (one, other)]
    return (parts[0] > parts[1]) - (parts[0] < parts[1])


db = sqlite3.connect(sys.argv[1])
db.create_collation("by_number", by_number)
db.executescript(open(sys.argv[2]).read())
versions = [(f"1.{number}",) for number in range(120)]
db.executemany("INSERT INTO release VALUES (?)", versions)
db.executemany("INSERT INTO note (version) VALUES (?)", versions)
db.commit()
END
is "a snapshot with a collation" "" \
    "$("$tool" releases.json --schema schema.sql --migrations 000*.sql --statements statements.sql 2>&1)"
is "references that are found with the program's collation" "0001-first has run
0002-words would run
exit 0" "$(try_on releases.json releases.sqlite)"
cd ../migrated

printf -- '-- The names\nCREATE TABLE person (\n  id integer primary key,\n  name TEXT NOT NULL\n) STRICT;\n' >0001-first.sql
is "a comment and spaces in the first" "exit 0" "$(migrated)"
echo 'DROP VIEW IF EXISTS grown;' >>0003-others.sql
echo 'CREATE VIEW grown AS SELECT name FROM person WHERE age > 17;' >>0003-others.sql
is "more SQL in the last" "exit 0" "$(migrated)"
is "more SQL in one that's released" "0003-others.sql:1: the SQL of this migration differs from released.json. A migration is only run once on a database, so put the change in a new one
exit 1" "$(migrated --released released.json)"
is "a release that isn't a snapshot" "0001-first.sql:1: it isn't a snapshot
exit 1" "$(migrated --released 0001-first.sql)"
mv 0003-others.sql others.sql
is "without one that's released" "0002-ages.sql:1: the next migration in released.json, 0003-others, is missing. A database on which it was run couldn't be used with this program" "$(migrated --released released.json | sed -n 1p)"
mv others.sql 0003-others.sql
echo 'DELETE FROM person;' >>0003-others.sql
is "one in which rows are deleted" "0003-others.sql:1: values of every column of person are lost or changed" "$(migrated | sed -n '1s/[.] If .*//p')"
echo '-- skip losses: they were only for a test' >>0003-others.sql
is "a reason for it" "exit 0" "$(migrated)"
echo 'UPDATE person SET name = trim(name);' >0004-trim.sql
is "one more after it" "exit 0" "$(migrated)"
sed -i.bak 's/^-- skip/-- no skip/' 0003-others.sql
is "one that has been tried before" "exit 0" "$(migrated)"
mv 0003-others.sql.bak 0003-others.sql
echo 'UPDATE person SET age = 1;' >>0002-ages.sql
changed="0002-ages.sql:1: the SQL of this migration differs from the snapshot. A migration is only run once on a database, so put the change in a new one. If this migration hasn't been run on any database yet, delete the snapshot and run the command again
exit 1"
is "more SQL in one before it" "$changed" "$(migrated)"
is "the same in CI" "$changed" "$(migrated --check)"
rm people.json
is "after deleting the snapshot" "exit 0" "$(migrated)"
sed -i.bak '/^DELETE/d' 0003-others.sql
rm 0003-others.sql.bak
is "a mistake in one before the last" "0003-others.sql:1: the SQL of this migration differs from the snapshot" "$(migrated | sed -n '1s/[.] A migration .*//p')"
rm people.json 0004-trim.sql
is "after deleting it again" "exit 0" "$(migrated)"
rm 0003-others.sql
is "without the last" "schema.sql:7: the index person_name isn't created by the migrations" "$(migrated | sed -n 1p)"
rm 0002-ages.sql
is "without the one before it" "0001-first.sql:1: the next migration in the snapshot, 0002-ages, is missing. If it hasn't been run on any database yet, delete the snapshot and run the command again" "$(migrated | sed -n 1p)"

exit "$failed"
