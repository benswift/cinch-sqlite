#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Run the test programs with Stage 3, the compiler that's written in Cinch.

    tools/stage3.py [FILE...]

Without a FILE, every program in tests and examples is run, and cinch-sqlite is tested, which is
checker/main.cinch. This compiler is included in a folder of compilers that's shared by projects,
which is linked as .work/cinch by `mise run setup`. Without such a folder, build it with
`tooling/bootstrap.sh --stage 3 build` in .work/cinch.

The modules of a program are found by one of Stage 3's commands, but not the rules behind
`deriving`. For the other command, a single file is required. So the modules of a program are
written to one file, with those of the library that are missing in `base.cpk`.

Some programs can't be built with it, and are left out. `reason` has the causes.
"""

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OWN = [ROOT / "src", ROOT, ROOT / "tests", *ROOT.glob("examples/*")]
LIBRARY = ROOT / ".work/cinch/packages/stdlib"
STAGE3 = ROOT / ".work/cinch/build/bootstrap/stage3"
SQLITE = ROOT / ".work/sqlite3.o"
TOOL = ROOT / "checker/main.cinch"

# An option that clang adds to its own. With ThinLTO, which is used by Stage 3, the functions that
# are only called by SQLite are left out of a program. workaround: address-of-an-export
WITHOUT_LTO = {"CCC_OVERRIDE_OPTIONS": "# +-fno-lto"}


def packed(package: Path) -> set[str]:
    """The names of the modules in a `base.cpk`."""
    data = package.read_bytes()

    def section(at: int) -> bytes:
        start, length = struct.unpack_from("<II", data, at)
        return data[start : start + length]

    strings, rows = section(16), section(24)
    text = strings[struct.unpack_from("<I", strings)[0] * 8 + 4 :]
    spans = (struct.unpack_from("<II", rows, at) for at in range(0, len(rows), 36))
    return {text[start : start + length].decode() for start, length in spans}


def modules(program: Path, base: set[str]) -> dict[str, str]:
    """The source of a program and of every module that it imports."""

    def source(module: str) -> Path | None:
        in_base = module in base and not module.startswith("meta/")
        places = OWN if in_base else [*OWN, LIBRARY]
        files = (place / f"{module}.cinch" for place in places)
        return next((file for file in files if file.is_file()), None)

    texts = {"main": program.read_text()}
    wanted = list(texts)
    while wanted:
        for module in re.findall(r"^import ([a-z0-9/-]+)", texts[wanted.pop()], re.M):
            if module not in texts and (file := source(module)):
                texts[module] = file.read_text()
                wanted.append(module)
    return texts


def reason(texts: dict[str, str]) -> str | None:
    """Why a program can't be built with Stage 3, unless it can."""
    if "sqlite/keep" in texts:
        return "sqlite/keep is required"
    # workaround: c-call-in-a-task
    if "spawn s" in texts["main"]:
        return "C is called in a task"
    return None


def joined(texts: dict[str, str]) -> str:
    text = "\n".join(f"-- source: {m}.cinch\n{text}" for m, text in texts.items())
    # These marks in Cinch's library are only required by the other compiler.
    # workaround: marker-for-one-compiler
    return re.sub(r"#\[diverges\]\n(?=pow-(loop|square):)", "", text)


def attempt(program: Path, base: set[str], objects: Path) -> str | None:
    """Build and run a program. The result is the error, if there is one."""
    runtime = json.loads(objects.read_text())["runtime_archive"]
    with tempfile.TemporaryDirectory(prefix="cinch-sqlite.") as name:
        folder = Path(name)
        (folder / "joined.cinch").write_text(joined(modules(program, base)))
        for snapshot in [*ROOT.glob("tests/*/*.json"), *program.parent.glob("*.json")]:
            if not (folder / snapshot.name).exists():
                (folder / snapshot.name).symlink_to(snapshot)
        options = ["--interfaces", STAGE3 / "base.cpk", "--objects", objects]
        clang = shutil.which("clang") or "clang"
        build = ["build", "--clang", clang, runtime, folder / "program", "joined.cinch"]
        built = subprocess.run(
            [STAGE3 / "cinch", *options, *build],
            cwd=folder,
            env=os.environ | WITHOUT_LTO,
            capture_output=True,
            text=True,
        )
        if built.returncode != 0:
            notes = [p.read_text() for p in folder.glob("*.diagnostics")]
            return "\n".join([built.stdout, built.stderr, *notes]).strip()
        (folder / "files").mkdir()
        for link in [*ROOT.glob("examples/*"), *program.parent.glob("model")]:
            (folder / "files" / link.name).symlink_to(link)
        if program == TOOL:
            return tool_trouble(folder / "program.exe")
        ran = subprocess.run(
            [folder / "program.exe"],
            cwd=folder / "files",
            capture_output=True,
            text=True,
            timeout=300,
        )
        expected = program.parent / "output.txt"
        if ran.returncode != 0:
            return f"{ran.stdout}{ran.stderr}\nstatus {ran.returncode}"
        if expected.exists() and ran.stdout != expected.read_text():
            return f"{ran.stdout}\ndiffers from {expected.name}"
    return None


def tool_trouble(tool: Path) -> str | None:
    """Test a build of cinch-sqlite, in the same way as in `mise run test`."""
    for script in [["tools/snapshots.sh", "--check"], ["tools/checker.sh"]]:
        ran = subprocess.run(
            ["sh", *script],
            cwd=ROOT,
            env=os.environ | {"TOOL": str(tool)},
            capture_output=True,
            text=True,
            timeout=300,
        )
        if ran.returncode != 0:
            return f"{ran.stdout}{ran.stderr}\nstatus {ran.returncode} of {script[0]}"
    return None


def main() -> int:
    if not (STAGE3 / "cinch").exists():
        print(f"there is no {STAGE3}: see tools/stage3.py", file=sys.stderr)
        return 2
    programs = [Path(name).resolve() for name in sys.argv[1:]] or [
        *sorted(ROOT.glob("tests/*.cinch")),
        *sorted(ROOT.glob("examples/*/main.cinch")),
        TOOL,
    ]
    base = packed(STAGE3 / "base.cpk")
    for program in list(programs):
        if cause := reason(modules(program, base)):
            print(f"left out {program.relative_to(ROOT)}: {cause}")
            programs.remove(program)
    with tempfile.TemporaryDirectory(prefix="cinch-sqlite.") as name:
        # Only one archive is linked with a program by Stage 3, so SQLite is added to a copy of it.
        settings = json.loads((STAGE3 / "base-objects.json").read_text())
        archive = Path(shutil.copy(settings["runtime_archive"], name))
        archive.chmod(0o644)
        subprocess.run(["ar", "r", archive, SQLITE], check=True)
        objects = Path(name) / "objects.json"
        objects.write_text(json.dumps(settings | {"runtime_archive": str(archive)}))
        with ThreadPoolExecutor(min(6, os.cpu_count() or 1)) as pool:
            results = pool.map(lambda p: attempt(p, base, objects), programs)
            failed = 0
            for program, trouble in zip(programs, results, strict=True):
                shown = program.relative_to(ROOT)
                print(f"FAILED {shown}\n{trouble}" if trouble else f"ok {shown}")
                failed += trouble is not None
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
