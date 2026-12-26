# SQLite's storage classes

`Value` has SQLite's five storage classes and no others, and a reader takes one of
them. There is no `Bool`, date or JSON value in the library.

SQLite has no such types. A date is text, or a number of days, or of seconds, and
only the program knows which. A library that chose one would read some databases
wrongly. Codecs for a program's own types are planned for M7.

Cinch's `effect/sql/backend` has a wider set, made for Postgres, and gives each
value to a decoder as bytes. For SQLite that would turn an integer into bytes and
back, and lose the difference between the classes.
