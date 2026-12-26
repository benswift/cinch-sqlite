#!/bin/sh
# Build and run test programs, several at a time:
#
#   tools/test.sh            every program in tests
#   tools/test.sh FILE...
#
# LEVEL and SQLITE work as in tools/module.sh.
set -eu
cd "$(dirname "$0")/.."

if [ "${1:-}" = --one ]; then
    if said=$(sh tools/module.sh run "$2" 2>&1); then
        echo "ok $2: $(printf '%s\n' "$said" | sed -n '$p')"
        exit
    fi
    printf 'FAILED %s\n%s\n' "$2" "$said"
    exit 1
fi

[ $# -gt 0 ] || set -- tests/*.cinch
printf '%s\n' "$@" | xargs -P "${JOBS:-6}" -n 1 sh tools/test.sh --one
