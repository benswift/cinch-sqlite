# Queries in files

Checked statements are in `.sql` files with a name for each. A tool checks them
with SQLite and writes a JSON file, and the compiler makes typed functions from
that.

The plan wanted `sql!{ … }` in the middle of Cinch code. A Cinch rule can read facts
and make declarations from them. At `ae445351`, where this began, neither compiler
tells a rule what an island contains. On the seed nothing fills the table that's
meant for it, and Stage 3 leaves out the text. A rule's functions can also call
themselves only a few thousand times, which is little for a parser of SQL.

The files have their own advantages. Editors know what they are, SQLite's shell can
run them, and a program that builds from the JSON file needs no database.

The checker doesn't know where a statement came from, so `sql!{ … }` can use it
later.
