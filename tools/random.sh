#!/bin/sh
# Check what cinch-sqlite claims of random statements, a hundred thousand or as many as asked
# for:
#
#   tools/random.sh [COUNT] [SEED]
#
# The same seed makes the same statements.
set -eu
cd "$(dirname "$0")/.."

if [ "${1:-}" = --batch ]; then
    uv run tests/random/statements.py "$3" 1000 >"$2/$3.sql"
    "$2/random" "$2/$3.sql" >"$2/$3.txt" || true
    exit
fi

seed=${2:-$(date +%s)}
folder=$(mktemp -d "${TMPDIR:-/tmp}/cinch-sqlite.XXXXXX")
trap 'rm -rf "$folder"' EXIT
trap 'exit 1' INT TERM
sh tools/module.sh build tests/random/main.cinch "$folder/random"
batches=$(((${1:-100000} + 999) / 1000))
seq "$seed" $((seed + batches - 1)) | xargs -P "$(getconf _NPROCESSORS_ONLN)" -n 1 sh tools/random.sh --batch "$folder"

cat "$folder"/*.txt | awk -v batches="$batches" -v seed="$seed" '
    / statements gave what was claimed, / { ended++; good += $1; bad += $7; failed += $13; next }
    { print }
    END {
        printf "%d statements gave what was claimed, %d did not, and SQLite could not run %d. The seed was %d\n", good, bad, failed, seed
        if (ended < batches) print batches - ended " batches of statements did not end"
        exit bad > 0 || ended < batches || good == 0
    }'
