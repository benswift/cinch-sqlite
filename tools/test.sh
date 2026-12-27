#!/bin/sh
# Build and run test programs, several at a time:
#
#   tools/test.sh            every program in tests and examples
#   tools/test.sh FILE...
#
# An example has to print what's in the output.txt beside it. LEVEL and SQLITE work as in
# tools/module.sh.
set -eu
cd "$(dirname "$0")/.."

if [ "${1:-}" = --one ]; then
    expected=$(dirname "$2")/output.txt
    # With CINCH_LEAK_CHECK a program also says that nothing is left, or fails
    if said=$(sh tools/module.sh run "$2" 2>&1) && said=$(printf '%s\n' "$said" | sed '/^cinch-leak: .* leaked=0$/d') && { [ ! -e "$expected" ] || [ "$said" = "$(cat "$expected")" ]; }; then
        echo "ok $2: $(printf '%s\n' "$said" | sed -n '$p')"
        exit
    fi
    printf 'FAILED %s\n%s\n' "$2" "$said"
    exit 1
fi

[ $# -gt 0 ] || set -- tests/*.cinch examples/*/main.cinch
printf '%s\n' "$@" | xargs -P "${JOBS:-6}" -n 1 sh tools/test.sh --one
