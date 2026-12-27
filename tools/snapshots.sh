#!/bin/sh
# Write the snapshots of the tests and examples: X/X.json from X/schema.sql,
# X/statements.sql and X/migrations. With --check, only say which aren't up to date. TOOL
# names another build of cinch-sqlite.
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
    "$tool" "$folder/$(basename "$folder").json" --schema "$folder/schema.sql" \
        --statements "$folder/statements.sql" "$@"
}

for statements in tests/*/statements.sql examples/*/statements.sql; do
    [ ! -f "$statements" ] || snapshot "$(dirname "$statements")" "$@" || failed=1
done
exit "$failed"
