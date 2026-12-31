#!/bin/sh
# Check, run or build a Cinch file with the library:
#
#   tools/module.sh check FILE...
#   tools/module.sh run FILE [ARGUMENT]...
#   tools/module.sh build FILE OUTPUT
#   tools/module.sh extension FILE OUTPUT
#
# The compiler looks for modules beside the entry file, and writes files there too. So a temporary
# folder is created for each file, with links to the library's sources, to the modules of the
# examples and to the snapshots. It's outside of the project, because in here, package.toml would
# apply, in which the tests are missing and the system's SQLite is linked.
#
# A program is run in a folder of its own. It contains links to the folders of the examples, and
# `model` is the one beside the program, if there is one. With LEVEL=3, the program is optimised.
# Set SQLITE to use another object file of SQLite.
set -eu
cd "$(dirname "$0")/.."

root=
trap 'rm -rf "$root"' EXIT
trap 'exit 1' INT TERM

folder() {
    rm -rf "$root"
    root=$(mktemp -d "${TMPDIR:-/tmp}/cinch-sqlite.XXXXXX")
    for entry in src/* checker tests/support examples/*/*.cinch examples/*/*.json tests/*/*.json "$(dirname "$1")"/*.json; do
        case "$entry" in
            */main.cinch | */extension.cinch) ;;
            *) [ ! -e "$entry" ] || ln -sf "$PWD/$entry" "$root/" ;;
        esac
    done
    cp "$1" "$root/entry.cinch"
}

build() {
    folder "$1"
    [ "${LEVEL:-0}" = 0 ] || export CINCH_BASE_ARTIFACT=0
    sh tools/cinch.sh build "$root/entry.cinch" --opt-level "${LEVEL:-0}" \
        --native-object "${SQLITE:-.work/sqlite3.o}" -o "$root/program"
}

action=$1
shift
case "$action" in
    check)
        for file in "$@"; do
            folder "$file"
            sh tools/cinch.sh check "$root/entry.cinch"
        done
        ;;
    run)
        build "$1"
        beside=$(dirname "$1")
        shift
        mkdir "$root/files"
        ln -s "$PWD"/examples/* "$root/files/"
        [ ! -d "$beside/model" ] || ln -s "$PWD/$beside/model" "$root/files/"
        (cd "$root/files" && ../program "$@")
        ;;
    build)
        build "$1"
        mv "$root/program" "$2"
        ;;
    extension)
        folder "$1"
        [ "${LEVEL:-0}" = 0 ] || export CINCH_BASE_ARTIFACT=0
        sh tools/cinch.sh build "$root/entry.cinch" --shared --opt-level "${LEVEL:-0}" -o "$root/library"
        mv "$root/library" "$2"
        ;;
    *)
        echo "usage: tools/module.sh check|run|build|extension FILE..." >&2
        exit 2
        ;;
esac
