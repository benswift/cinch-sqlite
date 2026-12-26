#!/bin/sh
# Write the snapshots of the tests and examples: X/X.json from X/schema.sql and
# X/statements.sql. With --check, only say which aren't up to date.
set -eu
cd "$(dirname "$0")/.."

[ -x .work/cinch-sqlite ] || {
    echo "there is no .work/cinch-sqlite: run mise run build" >&2
    exit 1
}
failed=0
for statements in tests/*/statements.sql examples/*/statements.sql; do
    [ -f "$statements" ] || continue
    folder=$(dirname "$statements")
    .work/cinch-sqlite "$folder/$(basename "$folder").json" --schema "$folder/schema.sql" --statements "$statements" "$@" || failed=1
done
exit "$failed"
