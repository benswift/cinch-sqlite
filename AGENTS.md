# cinch-sqlite

A SQLite library for Cinch, and a tool that checks a program's SQL when it's
built. Read [README.md](README.md) for how it's used,
[docs/architecture.md](docs/architecture.md) for how it works, and
[ROADMAP.md](ROADMAP.md) for what comes next.

- Run project commands with `mise exec --` or `mise run`: `setup` once, then
  `lint` and `test`. Before a commit that changes Cinch code, run `test:memory`,
  `test:optimised` and, if there's a `.work/cinch/build`, `test:stage3` too, and
  after a change to what `checker` claims of columns or parameters,
  `test:random`. `tools/module.sh check|run FILE` covers one file.
- Look for working syntax and library functions in `.work/cinch/packages/stdlib`
  and `.work/cinch/seed/tests/cinch`, and follow
  `.work/cinch/design/coding-style.md`. Cinch is too new to write from memory.
- Format with `.work/cinch/build/bootstrap/stage3/cinch fmt FILE...`. The
  compiler that `setup` builds where it finds no shared one has no formatter.
  Put a blank line after a file's first comment, because `fmt` moves a comment
  with the import below it.
- The library has no C code. A Cinch package can't carry any, so each program
  that uses one would have to compile it.
- Never infer a type that's narrower than SQLite guarantees. If the checker
  can't tell, it asks for the type in the SQL. Every value is checked again when
  it's read, whatever the checker found.
- [docs/guarantees.md](docs/guarantees.md) says what the types enforce and what
  they don't. Change it together with the code. Each misuse that shouldn't
  compile has a program in `tests/refuse`.
- Code that runs statements has to be proved to end, so that tasks can call it.
  Don't use `#[diverges]` in `src/sqlite`.
- Nothing goes to Cinch's own repository or forum without Ben's approval of the
  text.
- Commit small steps with `scope: description` subjects, only when the checks
  pass. Leave pushing to Ben.
