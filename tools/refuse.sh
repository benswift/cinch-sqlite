#!/bin/sh
# Check that none of the programs in tests/refuse can be compiled, for the reason in the second line
# of each after "-- refuse: ".
#
#   tools/refuse.sh            every program in tests/refuse
#   tools/refuse.sh FILE...
set -eu
cd "$(dirname "$0")/.."

if [ "${1:-}" = --one ]; then
    reason=$(sed -n '2s/^-- refuse: //p' "$2")
    said=$(sh tools/module.sh check "$2" 2>&1) && {
        echo "FAILED $2: there is no error"
        exit 1
    }
    case "$said" in
        *"$reason"*) [ -n "$reason" ] && echo "ok $2" ;;
        *)
            printf 'FAILED %s: the error should contain\n  %s\nand is\n  %s\n' "$2" "$reason" "$said"
            exit 1
            ;;
    esac
    exit
fi

[ $# -gt 0 ] || set -- tests/refuse/*.cinch
printf '%s\n' "$@" | xargs -P "${JOBS:-8}" -n 1 sh tools/refuse.sh --one
