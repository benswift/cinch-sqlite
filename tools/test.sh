#!/bin/sh
# Build and run test programs, several at a time:
#
#   tools/test.sh            every program in tests and examples, without those that start tasks
#   tools/test.sh FILE...
#
# The output of an example has to be the same as the output.txt beside it. LEVEL and SQLITE are the
# same as in tools/module.sh.
set -eu
cd "$(dirname "$0")/.."

if [ "${1:-}" = --one ]; then
    expected=$(dirname "$2")/output.txt
    # With CINCH_LEAK_CHECK, there is one more line if all memory was released. Otherwise the
    # program fails.
    if said=$(sh tools/module.sh run "$2" 2>&1) && said=$(printf '%s\n' "$said" | sed '/^cinch-leak: .* leaked=0$/d') && { [ ! -e "$expected" ] || [ "$said" = "$(cat "$expected")" ]; }; then
        echo "ok $2: $(printf '%s\n' "$said" | sed -n '$p')"
        exit
    fi
    printf 'FAILED %s\n%s\n' "$2" "$said"
    exit 1
fi

if [ $# -gt 0 ]; then
    printf '%s\n' "$@"
else
    # A task that calls C is rejected by the compiler. workaround: c-call-in-a-task
    grep -L 'spawn s' tests/*.cinch examples/*/main.cinch
fi | xargs -P "${JOBS:-6}" -n 1 sh tools/test.sh --one
