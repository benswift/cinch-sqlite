# SQLite's storage classes

`Value` has SQLite's five storage classes and no others, and a reader takes one
of them. SQLite has no dates, truth values or JSON values. A date is text, or a
number of days, or of seconds, and only the program knows which. So the library
doesn't guess, and the program can [say what a column holds](own-types.md).

Cinch's `effect/sql/backend` has a wider set, made for Postgres, and gives each
value to a decoder as bytes. For SQLite that would turn an integer into bytes
and back, and lose the difference between the classes.
