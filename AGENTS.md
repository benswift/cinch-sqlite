# cinch-sqlite

A SQLite library for Cinch, and a tool with which the SQL of a program is
checked when it's built. Read [README.md](README.md) for how it's used,
[docs/architecture.md](docs/architecture.md) for how it works, and
[ROADMAP.md](ROADMAP.md) for what comes next.

- Run project commands with `mise exec --` or `mise run`: `setup` once, then
  `lint` and `test`. Before a commit that changes Cinch code, run `test:memory`,
  `test:optimised` and, if there's a `.work/cinch/build`, `test:stage3` too, and
  after a change to the claims in `checker` about columns or parameters,
  `test:random`. `tools/module.sh check|run FILE` covers one file.
- Look for working syntax and library functions in `.work/cinch/packages/stdlib`
  and `.work/cinch/seed/tests/cinch`, and follow
  `.work/cinch/design/coding-style.md`. Cinch is too new to write from memory.
- Format with `.work/cinch/build/bootstrap/stage3/cinch fmt FILE...`. The
  compiler that's built by `setup` if there's no shared one has no formatter.
  Put a blank line after a file's first comment, because otherwise it's moved
  together with the import below it.
- The library has no C code. A Cinch package can't contain any, so it would have
  to be compiled for each program that uses the library.
- Never infer a type that's narrower than what's guaranteed in SQLite. If a type
  can't be inferred, it has to be declared in the SQL. Every value is checked
  again when it's read, even if its type was inferred.
- What's enforced with types, and what isn't, is described in
  [docs/guarantees.md](docs/guarantees.md). Change it together with the code.
  For each misuse that shouldn't compile, there's a program in `tests/refuse`.
- Code that runs statements has to be proved to end, so that it can be called in
  a task. Don't use `#[diverges]` in `src/sqlite`.
- In docs, comments and messages, use the usual technical terms, and only make
  people the subject of an active verb: "application data is stored in SQLite",
  instead of "the application stores its data in SQLite". Conventional phrases
  such as "a function returns" are fine.
- Nothing goes to Cinch's own repository or forum without Ben's approval of the
  text.
- Commit small steps with `scope: description` subjects, only when the checks
  pass. Leave pushing to Ben.
