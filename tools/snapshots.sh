#!/bin/sh
# Write the snapshots of the tests and examples: X/X.json from X/statements.sql, and from
# X/schema.sql and X/migrations if they exist. With --check, only list those that are out of date.
# Set TOOL to use another build of cinch-sqlite.
set -eu
cd "$(dirname "$0")/.."

tool=${TOOL:-.work/cinch-sqlite}
[ -x "$tool" ] || {
    echo "there is no $tool: run mise run build" >&2
    exit 1
}
failed=0

# The snapshot of a folder, with the arguments of this script
snapshot() {
    folder=$1
    shift
    [ ! -d "$folder/migrations" ] || set -- --migrations "$folder"/migrations/*.sql "$@"
    [ ! -f "$folder/schema.sql" ] || set -- --schema "$folder/schema.sql" "$@"
    "$tool" "$folder/$(basename "$folder").json" --statements "$folder/statements.sql" "$@"
}

for statements in tests/*/statements.sql examples/*/statements.sql; do
    [ ! -f "$statements" ] || snapshot "$(dirname "$statements")" "$@" || failed=1
done
exit "$failed"
