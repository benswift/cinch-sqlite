# Storage classes

`Value` has a constructor for each of SQLite's five storage classes, and each
function for reading a column is for one of them. There are no dates, booleans
or JSON values in SQLite. A date is stored as `TEXT`, or as a number of days or
seconds, and which of these it is depends on the program. So nothing is
converted automatically, and the type of a column can be
[declared](own-types.md).

There are more classes in Cinch's `effect/sql/backend`, which was designed for
PostgreSQL, and each value is passed to a decoder as bytes. For SQLite, an
integer would be converted to bytes and back, and the difference between the
storage classes would be lost.
