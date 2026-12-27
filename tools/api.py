#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.12"
# ///
"""Write src/sqlite/api.cinch, the assembly of an extension.

    api.py [--check]

An extension doesn't have SQLite's functions. The program that loads it passes it a table with
their addresses. So the module has a function of the same name for each, which jumps to its
address in that table.

What SQLite calls runs on a second stack, as src/sqlite/stack.cinch explains. So the module also
has a function for each of those, which changes to that stack and back.

With --check, only say whether the module is that of the SQLite that mise has.
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
MODULE = ROOT / "src" / "sqlite" / "api.cinch"
# Has the addresses for a program, in a table whose order the one here has to follow
CALLS = ROOT / "src" / "sqlite" / "extend.cinch"

# Those that run functions of the extension's author, and the one that loading begins with
DEEP = "call step inverse value final compare filter column begin".split()

HEADER = """\
-- The assembly of an extension: SQLite's functions, by way of a table with their addresses, and
-- those that change to a second stack. Only `sqlite/extension` and `sqlite/stack` need it.
--
-- tools/api.py has made this from SQLite's sqlite3ext.h, so don't edit it. That script has it in
-- lines, and says what it does. The places in SQLite's table stay the same from one version to
-- the next, and new ones come at the end.

export use-table, calls
"""

USE_TABLE = """
-- | Take SQLite's functions from a table, which has to be there as long as this library is.
prim use-table: I64 -> [IO] I64
"""

CALLS_HEADER = """
-- | The addresses of what SQLite calls, in the order that `sqlite/extend` has them. After them
-- come that of the word with the key of the stacks, and that of what frees a stack.
prim calls: I64 -> [IO] I64
"""

# The address of SQLite's table is in a word of the library's own, and NAME stands for each
# function in turn. Everything is hidden, so that no other library in the program can use it, and
# this one uses no other's. The registers are those that a call can change anyway.
#
# A function that changes the stack gets there with the address of the one to call in %rax or
# x16. It keeps that and the arguments, asks for the stack of this thread, and has one made if
# there's none. It stays on the stack that it's on if it can't get one, or if that's the second
# one already: then it's less than its size, 2^30, below the top.
X86 = {
    "word": """
        .pushsection .bss.LABEL,"aw",%nobits
        .balign 8
        .globl LABEL
        .hidden LABEL
        LABEL: .zero 8
        .popsection
    """,
    "text": '.pushsection .text.cinch_sqlite,"ax",%progbits',
    "function": """
        .globl NAME
        .hidden NAME
        .type NAME, %function
        NAME:
    """,
    "hidden": ".hidden NAME",
    "jump": """
        movq cinch_sqlite_api(%rip), %r11
        jmpq *cinch_at(%r11)
    """,
    "store": "movq $0, cinch_sqlite_api(%rip)",
    "store operands": '"r,~{memory}"',
    "deep": """
        leaq cinch_export_sqlite_\\name(%rip), %rax
        jmp cinch_sqlite_on_stack
    """,
    "on stack": """
        .cfi_startproc
        pushq %rbp
        .cfi_def_cfa_offset 16
        .cfi_offset %rbp, -16
        movq %rsp, %rbp
        .cfi_def_cfa_register %rbp
        pushq %rax
        pushq %rdi
        pushq %rsi
        pushq %rdx
        pushq %rcx
        pushq %r8
        movq cinch_sqlite_key(%rip), %rdi
        xorl %eax, %eax
        subq $$1, %rdi
        jb 1f
        call pthread_getspecific@PLT
        testq %rax, %rax
        jnz 1f
        movq cinch_sqlite_key(%rip), %rdi
        subq $$1, %rdi
        call cinch_export_sqlite_stack
        1:
        movq -8(%rbp), %r11
        movq -16(%rbp), %rdi
        movq -24(%rbp), %rsi
        movq -32(%rbp), %rdx
        movq -40(%rbp), %rcx
        movq -48(%rbp), %r8
        testq %rax, %rax
        jz 2f
        movq %rax, %r10
        subq %rsp, %r10
        shrq $$30, %r10
        jz 2f
        movq %rax, %rsp
        2:
        call *%r11
        movq %rbp, %rsp
        popq %rbp
        .cfi_def_cfa %rsp, 8
        ret
        .cfi_endproc
    """,
    "constants": '.pushsection .data.rel.ro,"aw"',
    "address": "leaq ${:private}cinch_sqlite_own${:uid}(%rip), $0",
}
ARM = {
    "deep": """
        adrp x16, cinch_export_sqlite_\\nameHIGH
        add x16, x16, LOWcinch_export_sqlite_\\nameOFFSET
        b cinch_sqlite_on_stack
    """,
    "jump": """
        adrp x16, cinch_sqlite_apiHIGH
        ldr x16, [x16, LOWcinch_sqlite_apiOFFSET]
        ldr x16, [x16, cinch_at]
        br x16
    """,
    "store": """
        adrp x16, cinch_sqlite_apiHIGH
        str $0, [x16, LOWcinch_sqlite_apiOFFSET]
    """,
    "store operands": '"r,~{x16},~{memory}"',
    "on stack": """
        .cfi_startproc
        stp x29, x30, [sp, #-80]!
        .cfi_def_cfa_offset 80
        .cfi_offset w30, -72
        .cfi_offset w29, -80
        mov x29, sp
        .cfi_def_cfa w29, 80
        stp x0, x1, [sp, #16]
        stp x2, x3, [sp, #32]
        stp x4, x16, [sp, #48]
        adrp x9, cinch_sqlite_keyHIGH
        ldr x9, [x9, LOWcinch_sqlite_keyOFFSET]
        cbz x9, 1f
        str x9, [sp, #64]
        sub x0, x9, #1
        bl pthread_getspecific
        mov x9, x0
        cbnz x9, 1f
        ldr x0, [sp, #64]
        sub x0, x0, #1
        bl cinch_export_sqlite_stack
        mov x9, x0
        1:
        ldp x0, x1, [sp, #16]
        ldp x2, x3, [sp, #32]
        ldp x4, x16, [sp, #48]
        cbz x9, 2f
        mov x10, sp
        sub x10, x9, x10
        lsr x10, x10, #30
        cbz x10, 2f
        mov sp, x9
        2:
        blr x16
        mov sp, x29
        .cfi_def_cfa wsp, 80
        ldp x29, x30, [sp], #80
        .cfi_def_cfa_offset 0
        .cfi_restore w30
        .cfi_restore w29
        ret
        .cfi_endproc
    """,
}
ARM_LINUX = {
    **X86,
    **ARM,
    "address": """
        adrp $0, ${:private}cinch_sqlite_own${:uid}
        add $0, $0, :lo12:${:private}cinch_sqlite_own${:uid}
    """,
}
ARM_MACOS = {
    **ARM,
    "word": """
        .pushsection __DATA,__data
        .balign 8
        .globl LABEL
        .private_extern LABEL
        LABEL: .quad 0
        .popsection
    """,
    # In __text it would be inside the function that has the assembly.
    "text": ".pushsection __TEXT,__cinch_sqlite,regular,pure_instructions",
    "function": """
        .globl NAME
        .private_extern NAME
        .balign 4
        NAME:
    """,
    "hidden": ".private_extern NAME",
    "constants": ".pushsection __DATA,__const",
    "address": """
        adrp $0, ${:private}cinch_sqlite_own${:uid}@PAGE
        add $0, $0, ${:private}cinch_sqlite_own${:uid}@PAGEOFF
    """,
}


def on_linux(text: str) -> str:
    return text.replace("HIGH", "").replace("OFFSET", "").replace("LOW", ":lo12:")


def on_macos(text: str) -> str:
    """C's names begin with a _ there. The assembler takes no unwind information inside that of
    another function, but debuggers follow the frame pointers."""
    text = re.sub(r"\.cfi_.*", "", text)
    text = text.replace("HIGH", "@PAGE").replace("OFFSET", "@PAGEOFF")
    return re.sub(
        r"(?<![\w}.])(?=cinch_(?:sqlite_(?:api|key|on_stack|own_)|export_)|sqlite3_|pthread_)",
        "_",
        text.replace("LOW", ""),
    )


PLATFORMS = [
    ("when arch x86_64", X86, on_linux),
    ("when os linux when arch aarch64", ARM_LINUX, on_linux),
    ("when os darwin when arch aarch64", ARM_MACOS, on_macos),
]


def header() -> str:
    """What SQLite gives to those who write extensions."""
    folder = subprocess.run(
        ["mise", "where", "http:sqlite"], capture_output=True, text=True, check=True
    ).stdout.strip()
    return Path(folder, "sqlite3ext.h").read_text()


def functions(header: str) -> list[str]:
    """The names of the functions in the order of the table, without `sqlite3_`."""
    start = header.index("struct sqlite3_api_routines {")
    table = re.sub(
        r"/\*.*?\*/", " ", header[start : header.index("\n};", start)], flags=re.DOTALL
    )
    # The first name with a star in brackets. Some take functions, which look the same.
    members = [
        found.group(1)
        for member in table.split(";")
        if (found := re.search(r"\(\s*(?:SQLITE_\w+\s*)?\*\s*(\w+)\s*\)\s*\(", member))
    ]
    if len(members) != table.count(";"):
        sys.exit(f"api.py: of {table.count(';')} members, {len(members)} are functions")
    names = {}
    for name, member in re.findall(
        r"#define\s+sqlite3_(\w+)\s+sqlite3_api->(\w+)", header
    ):
        names.setdefault(member, name)
    return [names[member] for member in members]


def called(module: str) -> list[str]:
    """What the table of a program has, in its order: names, and numbers."""
    found = re.search(r"\.quad ([^\\]*)", module)
    if not found:
        sys.exit("api.py: src/sqlite/extend.cinch has no table")
    return [
        word.strip().removeprefix("cinch_export_sqlite_")
        for word in found.group(1).split(",")
    ]


def jumps(platform: dict[str, str], names: list[str]) -> str:
    return f"""
        .ifndef cinch_sqlite_api
        {platform["word"].replace("LABEL", "cinch_sqlite_api")}
        {platform["text"]}
        .set cinch_at, 0
        .irp name, {", ".join(names)}
        {platform["function"].replace("NAME", "sqlite3_\\name")}
        {platform["jump"]}
        .set cinch_at, cinch_at + 8
        .endr
        .popsection
        .endif
        {platform["store"]}
    """


def stacks(platform: dict[str, str], table: list[str]) -> str:
    exports = {word for word in table if not word.isdigit()} | {
        *DEEP,
        "stack",
        "drop_stack",
    }
    words = [
        f"cinch_{'sqlite_own' if word in DEEP else 'export_sqlite'}_{word}"
        if word in exports
        else word
        for word in table
    ]
    return f"""
        .ifndef cinch_sqlite_key
        {platform["word"].replace("LABEL", "cinch_sqlite_key")}
        {platform["text"]}
        {platform["function"].replace("NAME", "cinch_sqlite_on_stack")}
        {platform["on stack"]}
        .irp name, {", ".join(DEEP)}
        {platform["function"].replace("NAME", "cinch_sqlite_own_\\name")}
        {platform["deep"]}
        .endr
        .popsection
        .irp name, {", ".join(sorted(exports))}
        {platform["hidden"].replace("NAME", "cinch_export_sqlite_\\name")}
        .endr
        .endif
        {platform["constants"]}
        .balign 8
        ${{:private}}cinch_sqlite_own${{:uid}}:
        .quad {", ".join(words)}
        .quad cinch_sqlite_key, cinch_export_sqlite_drop_stack
        .popsection
        {platform["address"]}
    """


def written(assembly: str) -> str:
    """Lines of assembly as LLVM has them in a string. `\\40` is an @, which the compiler would
    take for a function that has to be in `uses`."""
    lines = [line.strip() for line in assembly.splitlines() if line.strip()]
    for character, code in {"\\": "5C", '"': "22", "@": "40"}.items():
        lines = [line.replace(character, f"\0{code}") for line in lines]
    return "\\0A".join(lines).replace("\0", "\\")


def module(names: list[str], table: list[str]) -> str:
    text = HEADER + USE_TABLE
    for condition, platform, naming in PLATFORMS:
        text += f"""\
  unsafe llvm {{
    call void asm sideeffect "{written(naming(jumps(platform, names)))}", {platform["store operands"]}(i64 %0)
    ret i64 %0
  }} {condition}
"""
    text += CALLS_HEADER
    for condition, platform, naming in PLATFORMS:
        text += f"""\
  unsafe llvm {{
    %a = call i64 asm "{written(naming(stacks(platform, table)))}", "=r"()
    ret i64 %a
  }} {condition}
"""
    return text


def main() -> int:
    text = module(functions(header()), called(CALLS.read_text()))
    if "--check" not in sys.argv[1:]:
        MODULE.write_text(text)
        return 0
    if MODULE.read_text() == text:
        return 0
    print("src/sqlite/api.cinch isn't what tools/api.py makes now, so run that")
    return 1


if __name__ == "__main__":
    sys.exit(main())
