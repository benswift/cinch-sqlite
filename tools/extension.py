#!/usr/bin/env -S uv run --managed-python --script
# /// script
# requires-python = ">=3.12"
# ///
"""Load extensions in SQLite's shell and in Python, which each have a SQLite of their own.

Two are those in examples/helpers and examples/vectors, and the one in tests/loaded contains each
kind of function. LEVEL is the same as in tools/module.sh. Extensions can't be loaded in the Python
of macOS, so one of uv's is used.
"""

import ctypes
import faulthandler
import os
import random
import sqlite3
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from multiprocessing import get_context
from pathlib import Path

from api import functions, header

ROOT = Path(__file__).parent.parent
SUFFIX = ".dylib" if sys.platform == "darwin" else ".so"
# Without it, glibc only has room for one extension. It's read when a program starts.
# workaround: second-library-in-a-process
TUNABLES = {"GLIBC_TUNABLES": "glibc.rtld.optional_static_tls=4096"}
failed = 0


def check(what: str, got: object, wanted: object) -> None:
    global failed
    if got == wanted:
        print(f"ok {what}", flush=True)
    else:
        failed += 1
        print(f"FAILED {what}: expected {wanted!r}, got {got!r}", flush=True)


def build(source: str, folder: Path) -> Path:
    """The path without its suffix, which is added by SQLite."""
    path = folder / Path(source).parent.name
    subprocess.run(
        ["sh", "tools/module.sh", "extension", source, f"{path}{SUFFIX}"],
        cwd=ROOT,
        check=True,
    )
    return path


def connect(*extensions: Path) -> sqlite3.Connection:
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.enable_load_extension(True)
    for extension in extensions:
        db.load_extension(str(extension))
    return db


def first(db: sqlite3.Connection, sql: str, *values: object) -> object:
    """The first value that's returned by a statement, or its error."""
    try:
        return db.execute(sql, values).fetchone()[0]
    except sqlite3.Error as error:
        return str(error)


def column(db: sqlite3.Connection, sql: str, *values: object) -> list[object]:
    return [row[0] for row in db.execute(sql, values)]


def in_the_shell(helpers: Path) -> None:
    said = subprocess.run(
        [
            ROOT / ".work" / "sqlite3",
            ":memory:",
            f".load {helpers}",
            "SELECT part FROM split('a, b', ', ')",
            "SELECT median(value) FROM json_each('[3, 1, 10]')",
            "CREATE TABLE release (version TEXT COLLATE by_number PRIMARY KEY) STRICT",
            "INSERT INTO release VALUES ('1.10'), ('1.9'), ('1.2')",
            "SELECT version FROM release WHERE version > '1.2'",
        ],
        capture_output=True,
        text=True,
    )
    check(
        "the shell",
        said.stdout.split() + [said.stderr],
        ["a", "b", "3.0", "1.9", "1.10", ""],
    )


def each_kind(loaded: Path) -> None:
    db = connect(loaded)
    check(
        "statements when it's loaded",
        first(db, "SELECT version FROM loaded"),
        sqlite3.sqlite_version,
    )
    check(
        "a repeated argument",
        first(db, "SELECT joined('+', 1, 'é', NULL)"),
        "1+é+nothing",
    )
    check("a blob", first(db, "SELECT doubled(?)", b"a\0b"), b"a\0ba\0b")
    check("an effect", first(db, "SELECT process_id()"), os.getpid())
    check(
        "rows",
        db.execute("SELECT * FROM letters('aé')").fetchall(),
        [("a", 0, None), ("é", 1, "another")],
    )
    words = '["a", "ccc", "bb"]'
    check(
        "an aggregate",
        first(db, "SELECT longest(value) FROM json_each(?)", words),
        "ccc",
    )
    check("without rows", first(db, "SELECT longest(value) FROM json_each('[]')"), None)
    window = "SELECT total_of(value) OVER (ORDER BY value ROWS 1 PRECEDING) FROM json_each('[1, 2, 3]')"
    check("a window", column(db, window), [1, 3, 5])
    ordered = "SELECT value FROM json_each(?) ORDER BY value COLLATE backwards"
    check("a collation", column(db, ordered, words), ["ccc", "bb", "a"])
    check("a statement inside", first(db, "SELECT inside(?)", words), "ccc! bb! a!")
    check(
        "its own error", first(db, "SELECT doubled(NULL)"), "there's nothing to double"
    )
    check(
        "an error with rows", first(db, "SELECT * FROM letters('')"), "there's no text"
    )
    check(
        "another type",
        first(db, "SELECT sorted_count('5')"),
        "argument 1 of sorted_count() should be INTEGER, and is TEXT",
    )
    check(
        "outside of a FROM",
        first(db, "SELECT letters('a')"),
        "letters() returns rows, so it can only be used in a FROM clause",
    )
    try:
        db.load_extension(str(loaded))
        why = "no error"
    except sqlite3.Error as error:
        why = str(error)
    check(
        "an extension that can't start",
        why.removeprefix("error during initialization: "),
        "it can't start: table loaded already exists",
    )
    check("after that", first(db, "SELECT joined('+', 1, 2)"), "1+2")
    db.close()


def two_in_one(helpers: Path, loaded: Path) -> None:
    for extensions in [(helpers, loaded), (loaded, helpers)]:
        db = connect(*extensions)
        both = "SELECT joined('+', median(place), longest(part)) FROM letters('abc'), split('a, bcd', ', ')"
        check(
            f"{extensions[0].name} and {extensions[1].name}",
            first(db, both),
            "something+bcd",
        )
        db.close()


def with_a_file(vectors: Path) -> None:
    """A model is read when the extension of examples/vectors is loaded."""
    os.environ["EMBEDDING_MODEL"] = "nowhere"
    try:
        connect(vectors)
        why = "no error"
    except sqlite3.Error as error:
        why = str(error)
    check(
        "a missing file",
        why.removeprefix("error during initialization: "),
        "there's no model to read in the folder nowhere",
    )
    os.environ["EMBEDDING_MODEL"] = str(ROOT / "examples/vectors/model")
    db = connect(vectors)
    db.execute("CREATE TABLE note (text, vector AS (embed(text)) STORED)")
    notes = [
        "The boiler gets its yearly service in March.",
        "The cat is due for her vaccinations on Monday.",
    ]
    db.executemany("INSERT INTO note (text) VALUES (?)", [[note] for note in notes])
    closest = "SELECT text FROM note ORDER BY similarity(vector, embed(?)) DESC LIMIT 1"
    check("a file", first(db, closest, "a trip to the vet"), notes[1])
    db.close()


def deep(helpers: Path, loaded: Path) -> None:
    """For a list of a million, far more is required than the stack of a thread."""
    size = 1_000_000
    db = connect(helpers, loaded)

    def act() -> list[object]:
        return [
            first(db, "SELECT sorted_count(?)", size),
            first(db, "SELECT count(*) FROM split(?, ', ')", ", ".join("a" * size)),
            first(db, "SELECT median(place) FROM letters(?)", "ab" * (size // 2)),
        ]

    wanted = [size + 1, size, (size - 1) / 2]
    check("deep calls", act(), wanted)
    # The smallest size that's allowed in Python on every system
    threading.stack_size(256 * 1024)
    with ThreadPoolExecutor(1) as other:
        check("deep calls on another thread", other.submit(act).result(), wanted)
    threading.stack_size(0)
    db.close()


def by_number(text: str) -> list[object]:
    """A key with the same order as by_number, for strings with lower-case letters and no zeros."""
    parts, digits = [], ""
    for letter in [*text, ""]:
        if letter.isdigit():
            digits += letter
            continue
        parts += [int(digits)] if digits else []
        parts += [ord(letter) + 10**9] if letter else []
        digits = ""
    return parts


def from_threads(helpers: Path, loaded: Path) -> None:
    """Many threads at once, each with a connection that was opened in another one."""

    def act(db: sqlite3.Connection, seed: int) -> int:
        chance = random.Random(seed)
        wrong = 0
        for _ in range(150):
            words = [
                "".join(chance.choices("abc123", k=chance.randint(1, 6)))
                for _ in range(chance.randint(1, 20))
            ]
            text = " ".join(words)
            split = "SELECT part FROM split(?, ' ')"
            wrong += column(db, split, text) != words
            wrong += column(
                db, f"{split} ORDER BY part COLLATE by_number", text
            ) != sorted(words, key=by_number)
            wrong += (
                first(db, "SELECT longest(letter) FROM letters(?)", text) != text[0]
            )
            numbers = sorted(
                chance.random() for _ in range(2 * chance.randint(1, 9) - 1)
            )
            middle = first(db, "SELECT median(value) FROM json_each(?)", str(numbers))
            wrong += middle != numbers[len(numbers) // 2]
        return wrong

    connections = [connect(helpers, loaded) for _ in range(8)]
    with ThreadPoolExecutor(8) as threads:
        check("eight threads", sum(threads.map(act, connections, range(8))), 0)
    for db in connections:
        db.close()


def memory(helpers: Path, loaded: Path) -> None:
    def used(kind: str) -> int:
        """In kB: `rss` for memory, `vsz` for addresses"""
        said = subprocess.run(
            ["ps", "-o", f"{kind}=", "-p", str(os.getpid())],
            capture_output=True,
            check=True,
        )
        return int(said.stdout)

    def left(kind: str, limit: int, act: Callable[[], object]) -> str:
        """The memory that isn't released after each of five rounds, if there's some in all of them.
        After a single round, there can be some for another reason, such as large pages."""
        rounds = []
        for _ in range(5):
            before = used(kind)
            act()
            rounds.append(used(kind) - before)
        return f"{rounds} kB" if min(rounds) > limit else "nothing"

    def use() -> None:
        db = connect(helpers, loaded)
        first(db, "SELECT median(place) FROM letters('abc')")
        first(db, 'SELECT inside(\'["a", "b"]\')')
        first(db, "SELECT doubled(NULL)")
        db.close()

    def connections() -> None:
        for _ in range(500):
            use()

    def threads() -> None:
        for _ in range(10):
            thread = threading.Thread(target=use)
            thread.start()
            thread.join()

    connections()
    check("left after 500 connections", left("rss", 50, connections), "nothing")
    check("left after 10 threads", left("vsz", 2**20, threads), "nothing")


def fails_first(loaded: Path) -> list[object]:
    """The results if the first load fails, on a thread that then ends. The library is closed by
    SQLite at that point, and the thread still has a stack from it."""

    def act(before: str) -> object:
        db = connect()
        db.execute(before)
        try:
            db.load_extension(str(loaded))
        except sqlite3.Error as error:
            return str(error).removeprefix("error during initialization: ")
        return first(db, "SELECT sorted_count(2)")

    said = []
    for before in ["CREATE TEMP TABLE loaded (version)", "SELECT 1"]:
        with ThreadPoolExecutor(1) as thread:
            said.append(thread.submit(act, before).result())
    return said


def exported(loaded: Path) -> None:
    library = ctypes.CDLL(f"{loaded}{SUFFIX}")
    names = [
        "sqlite3_loaded_init",
        "sqlite3_step",
        "cinch_export_sqlite_call",
        "cinch_sqlite_api",
    ]
    here = [name for name in names if hasattr(library, name)]
    check(
        "names that aren't hidden",
        [name for name in here if name != "sqlite3_step"],
        names[:1],
    )


def too_old(loaded: Path) -> None:
    """An older SQLite, which is only a table of functions here. The library is then left with this
    table, so this has to be the last test."""
    library = ctypes.CDLL(f"{loaded}{SUFFIX}")
    allocate = ctypes.CDLL(None).malloc
    allocate.restype, allocate.argtypes = ctypes.c_void_p, [ctypes.c_size_t]
    version = ctypes.CFUNCTYPE(ctypes.c_int)(lambda: 3037002)
    malloc = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_uint64)(allocate)
    names = functions(header())
    table = (ctypes.c_void_p * len(names))()
    table[names.index("libversion_number")] = ctypes.cast(
        version, ctypes.c_void_p
    ).value
    table[names.index("malloc64")] = ctypes.cast(malloc, ctypes.c_void_p).value
    message = ctypes.c_char_p()
    code = library.sqlite3_loaded_init(None, ctypes.byref(message), table)
    check(
        "a SQLite that's too old",
        (code, message.value),
        (1, b"SQLite 3.38 or later is required for the extension"),
    )


def main() -> int:
    if os.environ | TUNABLES != os.environ:
        os.execve(sys.executable, [sys.executable, *sys.argv], os.environ | TUNABLES)
    faulthandler.enable()
    print(
        f"Python {sys.version.split()[0]} with SQLite {sqlite3.sqlite_version}",
        flush=True,
    )
    with tempfile.TemporaryDirectory() as name:
        folders = ["examples/helpers", "examples/vectors", "tests/loaded"]
        with ThreadPoolExecutor() as threads:
            helpers, vectors, loaded = threads.map(
                lambda folder: build(f"{folder}/extension.cinch", Path(name)), folders
            )
        in_the_shell(helpers)
        each_kind(loaded)
        two_in_one(helpers, loaded)
        with_a_file(vectors)
        # With this setting, freed memory isn't released
        if "CINCH_RC_DEBUG" not in os.environ:
            memory(helpers, loaded)
        deep(helpers, loaded)
        from_threads(helpers, loaded)
        with ProcessPoolExecutor(1, mp_context=get_context("spawn")) as other:
            wanted = ["it can't start: table loaded already exists", 3]
            check(
                "a first load that fails",
                other.submit(fails_first, loaded).result(),
                wanted,
            )
        exported(loaded)
        too_old(loaded)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
