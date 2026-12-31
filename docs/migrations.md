# Migrations

A database is often used longer than the version of the program with which it
was created. If other tables are required in a new version, the existing ones
are changed with a migration. This page is about writing, checking and running
migrations. The reasons for the design are in
[decisions/migrations.md](decisions/migrations.md), and the code is from
[examples/notes](../examples/notes).

## Files

Put each change in a separate file with a number and a name: `0001-first.sql`,
`0002-tags.sql`. The numbers start at 1 and have no gaps. The first file
contains the tables for an empty database, and each of the others is a change to
the result of the ones before it. There are three in the example, and this is
the second, `0002-tags.sql`:

```sql
CREATE TABLE tag (
  note INT NOT NULL REFERENCES note ON DELETE CASCADE,
  name TEXT NOT NULL,
  PRIMARY KEY (note, name)
) STRICT, WITHOUT ROWID;
```

`schema.sql` always contains the current tables. So to change a table, edit
`schema.sql` and add a new file with the same change. Then run:

```sh
cinch-sqlite notes.json --schema schema.sql --migrations migrations/*.sql --statements statements.sql
```

The files are run on an empty database, and the result is compared with
`schema.sql`, token by token. Comments, white space, and the case and quotes of
a name are ignored. Differences such as a missing constraint, a column in
another position, or an index that was deleted with its table are errors.

Once a file has been run on a database, it mustn't be changed any more. The
files are recorded in the snapshot, and a change to any of them is an error,
except for the newest one, which you're probably still writing. Comments can
always be changed. If you have to change an older file, and it hasn't been run
on any database yet, delete the snapshot and run the command again.

## Running migrations

```cinch
-- | Open the database, and migrate it to the schema that this program was built with.
open-notes: String -> [IO] Result Error (Conn ReadWrite)
open-notes path = do
  db <-? sqlite/open path
  updated <- sqlite/migrate (borrow db) migrations
  case updated of
    Ok _ -> Ok db
    Err failed -> do
      sqlite/close db
      Err failed
```

`migrations` is generated from the snapshot by the compiler. Use `migrate` to
run the files that haven't been run on a database yet, in order and in one
transaction. It returns their names. For a new database, all of them are run.
Then the tables, columns, keys, references, indexes and triggers of the database
are compared with those that the program was built with. If there's nothing to
run, this takes 0.2 ms for seven tables and 0.9 ms for forty.

Call it directly after `open`, outside a transaction. If
[application-defined functions](sql-support.md#application-defined-functions)
are used in the tables or in the files, add them first. If two programs start at
the same time, the second one waits for the first, and then there's nothing left
to do. The limit for waiting is five seconds, unless it's changed with
`busy-timeout`. In a program that only reads, call `pending` instead. It returns
the names of the files that are missing in the database, and if there are none,
the tables are compared in the same way.

## Errors

After an error, the database is unchanged. An error from SQLite starts with the
name of the file, as in
`migration 0003-days: NOT NULL constraint failed: new_note.text`. The others are
`Incompatible`, with one of these reasons:

- `Newer`: the database was used with a later version of the program. Use that
  version, or a copy of the database from before.
- `Replaced`: another file with this number was run on the database. Restore
  that file from version control, and put the change in a new one.
- `Unknown`: the database contains tables but no record of migrations, and these
  tables aren't the result of any of the files. For what to do, see
  [Databases without a record](#databases-without-a-record).
- `Changed`: the tables were changed without a migration, for example by hand.
  The differences are listed in the error.
- `Dangling`: there would be references to rows that were deleted by the
  migrations.

## Testing with rows

Many mistakes aren't noticed with empty tables. So each new file is also run on
copies of the database with a few rows, all of them valid in the tables at that
point. It's an error if

- the migration fails,
- a value is lost or changed in a column that still exists afterwards,
- a row with a reference to a missing one is left, or
- the ID of a deleted row could be used again in a table with `AUTOINCREMENT`.

You may know more about your rows than what's in the schema. In that case, write
the reason in the file, and that part of the test is skipped:

```sql
-- skip losses: every date in the old column is valid for julianday()
```

| comment                 | what's skipped                                                   |
| ----------------------- | ---------------------------------------------------------------- |
| `-- skip nulls: …`      | rows with `NULL` in the columns in which it's allowed            |
| `-- skip duplicates: …` | rows that only differ in their keys                              |
| `-- skip types: …`      | values of another type than their column's                       |
| `-- skip losses: …`     | the search for lost values, and for IDs that could be used again |
| `-- skip references: …` | the search for references to missing rows                        |
| `-- skip rows: …`       | everything, so the file is only run without rows                 |

Values of another type are only used in tables that aren't `STRICT`. A table
remains empty if none of the sample rows satisfies its `CHECK` constraints.

The rows are made up, and so are the results of application-defined functions,
which can't be called by the command. So it can't be checked whether a
conversion is correct. Test it with your own rows in a database from an earlier
version, which you can create with `up-to`:

```cinch
as-the-first-version: String -> [IO] Result Error Unit
as-the-first-version path = do
  opened <-? sqlite/open path
  using db <- opened with sqlite/close
  _ <-? sqlite/migrate db (sqlite/up-to 1 migrations)
  sqlite/exec-script db "INSERT INTO note (text, due) VALUES ('Water the lemon tree', '2026-12-28')"
```

## Changing a table

Use `ALTER TABLE` to add, rename or drop a column, or to rename a table.

- A new column comes after the others, so put it there in `schema.sql` too. With
  `NOT NULL`, a default is required. A default has to be a constant here, and
  `CURRENT_TIMESTAMP` isn't one.
- Before you drop a column, drop the indexes, views and triggers in which it's
  used. A column that's a key or `UNIQUE` can't be dropped this way.

For any other change, create the table again:

```sql
CREATE TABLE new_note (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL,
  due INT
) STRICT;

INSERT INTO new_note (id, text, due)
SELECT id, text, julianday(due) - julianday('1970-01-01') FROM note;

DROP TABLE note;
ALTER TABLE new_note RENAME TO note;
```

- Keep to this order. If you rename the old table first, the references in other
  tables are renamed as well.
- The indexes and triggers of the old table are deleted with it. Create them
  again at the end.
- The last statement fails if the table is used in a view or in a trigger of
  another table. Drop the view or the trigger at the start, and create it again
  at the end.
- Name the columns in the `INSERT`. With `SELECT *`, values end up in the wrong
  columns if the order has changed. Leave out generated columns.
- A value of the wrong type is an error if the new table is `STRICT` and the old
  one isn't, unless it's converted with a `CAST`.
- With `AUTOINCREMENT`, the IDs of deleted rows could be used again for new
  ones. To prevent this, copy the last ID before the `DROP TABLE`:
  `UPDATE sqlite_sequence SET seq = (SELECT seq FROM sqlite_sequence WHERE name = 'event') WHERE name = 'new_event';`

Foreign keys aren't enforced while migrations are run. Otherwise, the rows of
other tables that refer to a table with `ON DELETE CASCADE` would be deleted by
a `DROP TABLE`. This also means that these rows aren't deleted by a `DELETE` in
a migration, so delete them there too. At the end, `migrate` fails if there are
more broken references than before, unless foreign keys are turned off in the
program.

`BEGIN`, `COMMIT`, `VACUUM` and `ATTACH` can't be used in a file, and the only
pragmas that can are `user_version` and `application_id`. If much space is freed
by a migration, run `VACUUM` in the program when the name of that migration is
returned by `migrate`.

If Cinch code is required for a change, add a column that can be `NULL` in a
migration, and set its value in the program wherever it's `NULL`. If the program
is stopped halfway, it can go on from there the next time.

## Going back

A migration can't be reversed. In an older version of the program, the error is
`Newer`, and data that was deleted by `DROP TABLE` or `DROP COLUMN` is lost for
good. So keep a copy from before. In a program, you can save the database with
`backup` first, if `pending` returns any names.

Use `--try` with a copy of the real database to see what would happen to it. The
copy isn't changed:

```sh
cinch-sqlite notes.json --try copy.db
```

Each migration is printed with `has run` or `would run`, or the error that would
be returned by `migrate`. If the SQL of a table, an index, a view or a trigger
would then differ from the result of the files, the first difference is printed.
For example, another `CHECK` constraint, or another trigger with the same name,
isn't noticed by `migrate`.

## In CI

With `--check`, the command fails if the snapshot is out of date. A change to
the newest migration is still accepted, because it isn't known whether that has
been released. To include this in the check, add the snapshot of the last
release:

```sh
git show "$(git describe --tags --abbrev=0):notes.json" >released.json
cinch-sqlite notes.json --schema schema.sql --migrations migrations/*.sql \
  --statements statements.sql --released released.json --check
```

On GitHub, set `fetch-depth` to 0 for `actions/checkout`, so that the tags are
fetched.

## Databases without a record

The migrations that were run are recorded in the table `_cinch_migrations`. If a
program had no migrations until now, there's no such table in its databases.
Write the first file so that its result is the tables of those databases. Use
`cinch-sqlite --dump DATABASE` to print their SQL.

Such a database is then recognised by its tables in `migrate`, and the record is
created. Test the files on one database of each kind
[with `--try`](#going-back), because the tables can be the same for `migrate`
and still have other constraints. If there are databases from several versions,
the tables of each version have to be the result of one of the files. In the
record, `applied` is `NULL` for the migrations that such a database already
contained, because the time isn't known.
