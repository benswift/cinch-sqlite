# Migrations

Migrations are numbered SQL files. `cinch-sqlite` checks them and writes them to
the snapshot, and `migrate` runs those that a database lacks.
[migrations.md](../migrations.md) is the guide, and this page has the reasons.

## The schema keeps files of its own

The migrations have to make what `schema.sql` describes. They alone would be
enough to make the tables, but then no file would show the tables as they are,
and nothing would notice an index that a migration forgot. In exchange, every
change is written twice.

The tool compares the SQL of the two by its words. `ALTER TABLE` edits the SQL
that SQLite keeps, but it leaves the rest of it as it was written.

## New databases run the migrations

`migrate` could make a new database from `schema.sql`, which is quicker. Then a
program would have two ways to its tables, and its author would mostly test the
one for new databases. With a single way, each test that begins with an empty
database runs the migrations.

## They run in one transaction

A database is either as it was before or up to date, so there's nothing to
repair after a failure or a power cut. The statements that can't be in a
transaction, such as `VACUUM`, can't be in a migration.

## The record is a table

SQLite keeps a number for the program, `user_version`, but a number can't show
that a file has changed since the database ran it. The table `_cinch_migrations`
has the name and checksum of each one, and `user_version` stays free for the
program.

The checksum is over the words of a file, so that a comment can change. It's
64-bit FNV-1a, which finds mistakes and doesn't stop anyone who wants a file to
have the same checksum.

## The schema is compared each time

The tool checks a program's statements with a certain schema, and `migrate` is
where the program finds out whether the database has it. It costs less than a
millisecond.

It compares what SQLite's pragmas say of the tables. The SQL that SQLite keeps
can differ between two databases with the same tables, because `ALTER TABLE`
puts quotes around names and comments stay in it. On a set of odd tables, the
answers of the pragmas were the same from SQLite 3.38 to 3.55. They say nothing
of CHECK constraints, the collation of a column, how a generated column is
computed, or what a view or a trigger does. They give a type and a default as
they were written, so the comparison leaves out a default that's an expression,
and the length in `VARCHAR(80)`. Otherwise, a database could seem to have other
tables because a file was laid out again after it had run. The tool compares all
of these by their words, because it has the SQL: the migrations with
`schema.sql`, and with `--try` those of a database.

Other tables, indexes and triggers are no error. Litestream keeps tables of its
own in a database, for example, and an index that somebody adds by hand changes
no result.

The same comparison recognises a database that has no record yet.

## New files are tried with rows

An empty table hides many mistakes. `ADD COLUMN … NOT NULL` without a default
fails as soon as there's one row, and `INSERT INTO new SELECT * FROM old` puts
values into the wrong columns if their order has changed. The tool makes rows
that the old schema allows, so what it reports could happen in some database.
The author may know that it can't in any real one, and says so in the file.

A file is tried until the snapshot has a newer one. So a later version of the
tool that finds more doesn't stop a build because of a file that has long run
everywhere.

## What there isn't

- **A way back.** A migration that undoes another can't bring back the data that
  it deleted. A copy of the database can.
- **Cinch code between two migrations.** The tool couldn't run it, so it
  couldn't compare what comes out with the schema.
- **Joining old migrations into one.** It would save time for new databases if a
  program had hundreds.
- **Migrations that older versions of a program can live with,** such as a new
  table. An older version always stops with `Newer`. A mark in the record could
  allow it later.
- **A type for a connection that `migrate` has checked.** Every statement would
  need it, also in programs without migrations.
