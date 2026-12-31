# Migrations

Migrations are numbered SQL files. They're checked and written to the snapshot
by `cinch-sqlite`, and those that are missing in a database are run with
`migrate`. This page contains the reasons for the design. For how to use them,
see the [guide](../migrations.md).

## Separate schema files

The result of the migrations has to be the schema in `schema.sql`. The
migrations alone would be enough to create the tables, but then the current
tables wouldn't be visible in any file, and an index that was forgotten in a
migration wouldn't be noticed. The disadvantage is that every change is written
twice.

The SQL of the two is compared token by token. The stored SQL of a table is
edited by `ALTER TABLE`, but the rest of it remains as it was written.

## Migrations for new databases

A new database could be created from `schema.sql`, which would be faster. Then
there would be two ways to create the tables, and mostly the one for new
databases would be tested. With a single way, the migrations are run in every
test that starts with an empty database.

## One transaction

A database is either unchanged or up to date, so there's nothing to repair after
an error or a power cut. Statements that aren't possible in a transaction, such
as `VACUUM`, can't be used in a migration.

## A table for the record

Each SQLite database contains a number that can be used by the program,
`user_version`, but with a number, it wouldn't be noticed if a file has changed
since it was run. The table `_cinch_migrations` contains the name and the
checksum of each migration, and `user_version` remains available to the program.

The checksum is computed from the tokens of a file, so that comments can be
changed. It's a 64-bit FNV-1a hash, which is enough to find mistakes, but not to
prevent somebody from creating a file with the same checksum.

## Comparing the schema

The statements of a program are checked with a certain schema. In each call of
`migrate`, this schema is compared with that of the database, which takes less
than a millisecond.

The results of SQLite's pragmas for the tables are compared. The stored SQL can
differ between two databases with the same tables, because names are quoted by
`ALTER TABLE`, and comments are stored as well. For a set of unusual tables, the
results of the pragmas were the same from SQLite 3.38 to 3.55. They don't
include `CHECK` constraints, the collation of a column, the expression of a
generated column, or the content of a view or a trigger. Types and defaults are
returned as they were written, so a default that's an expression, and the length
in `VARCHAR(80)`, are left out of the comparison. Otherwise, a database could
appear to have other tables because a file was formatted again after it was run.
All of these are compared token by token in the checker, where the SQL is
available: the result of the migrations with `schema.sql`, and with `--try` also
with the SQL in a database.

Additional tables, indexes and triggers aren't an error. For example, there are
extra tables in a database that's used with Litestream, and an index that
somebody adds by hand has no influence on results.

A database without a record of migrations is also recognised by these results.
In this case, they have to match exactly, so an additional table, index or
trigger is an error.

## Testing with rows

Many mistakes aren't noticed with an empty table. `ADD COLUMN … NOT NULL`
without a default fails as soon as there's one row, and with
`INSERT INTO new SELECT * FROM old`, values end up in the wrong columns if their
order has changed. The sample rows are allowed by the old schema, so everything
that's reported could happen in some database. If you know that it can't happen
in a real one, you can write that in the file.

A file is tested until there's a newer one in the snapshot. So if more mistakes
are found by a later version of the checker, a build doesn't fail because of a
file that has long been run everywhere.

## Not included

- **Reversing a migration.** Data that was deleted can't be restored by another
  migration. For that, a copy of the database is required.
- **Cinch code between two migrations.** It couldn't be run by the checker, so
  the result couldn't be compared with the schema.
- **Combining old migrations.** It would save time for new databases if a
  program had hundreds of them.
- **Migrations that are compatible with older versions of a program,** such as a
  new table. In an older version, the error is always `Newer`. This could be
  allowed later with a mark in the record.
- **A type for connections that were checked by `migrate`.** It would be
  required for every statement, even in programs without migrations.
