#!/bin/sh
# Check the claims of cinch-sqlite about random statements, 100,000 of them by default:
#
#   tools/random.sh [COUNT] [SEED]
#
# The statements are the same for the same seed.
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
    /^total / { ended++; good += $2; bad += $3; failed += $4; columns += $5; typed += $6; single += $7; next }
    { print }
    END {
        printf "The claims were right for %d statements and wrong for %d, and %d could not be run in SQLite. ", good, bad, failed
        printf "The type of %d%% of the columns was known, and %d%% of the statements were known to return at most one row. ", 100 * typed / (columns + !columns), 100 * single / (good + bad + !(good + bad))
        printf "The seed was %d\n", seed
        if (ended < batches) print batches - ended " batches of statements did not end"
        exit bad > 0 || ended < batches || good == 0
    }'
