# Migrations

A database can outlive the program that made it. When a new version of the
program needs other tables, a migration changes those that are there. This page
says how to write, check and run them, and
[decisions/migrations.md](decisions/migrations.md) why they work like this. The
code is from [examples/notes](../examples/notes).

## Files

Put each change in a file of its own, called by a number and a name:
`0001-first.sql`, `0002-tags.sql`. The numbers begin at 1 and have no gaps. The
first file makes the tables in an empty database, and each of the others changes
what the ones before it left. The example has three, and this is the second,
`0002-tags.sql`:

```sql
CREATE TABLE tag (
  note INT NOT NULL REFERENCES note ON DELETE CASCADE,
  name TEXT NOT NULL,
  PRIMARY KEY (note, name)
) STRICT, WITHOUT ROWID;
```

`schema.sql` still has the tables as they are now. So a change to the tables is
a change to `schema.sql` and a new file that makes the same change:

```sh
cinch-sqlite notes.json --schema schema.sql --migrations migrations/*.sql --statements statements.sql
```

The tool runs the files on an empty database and compares what they make with
`schema.sql`, word by word. Comments, spaces, and the case and quotes of a name
don't count. So it finds a constraint that's missing, a column in another place,
and an index that went away with its table.

After a database has run a file, the file has to stay as it is. The tool knows
the files from the last snapshot, and rejects a change to any of them except the
newest, which you're probably still writing. Comments can always change. If you
have to change an older one and no database has run it yet, delete the snapshot
and run the tool again.

## Running them

```cinch
-- | Open the notes, and bring the file to the tables that this program was built with.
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

The compiler makes `migrations` from the snapshot. `migrate` runs the files that
a database lacks, in order and in one transaction, and gives their names. A new
database runs all of them. Then it checks that the database has the tables,
columns, keys, references, indexes and triggers that the program was built with.
If there's nothing to run, it takes 0.2 ms for seven tables and 0.9 ms for
forty.

Call it right after `open`, outside a transaction. If the tables or the files
use [functions of the program](sql-support.md#functions-of-the-program), add
those first. If two programs start at the same time, the second one waits for
the first and then has nothing to do. It waits for five seconds, unless
`busy-timeout` says otherwise. A program that only reads can call `pending`
instead. It gives the names of the files that the database lacks, and makes the
same check if there are none.

## When it fails

The database stays as it was. An error from SQLite has the name of the file
before it, as in
`migration 0003-days: NOT NULL constraint failed: new_note.text`. The others are
`Incompatible`, with one of these reasons:

- `Newer`: a later version of the program has used this database. Use that
  version, or a copy of the database from before.
- `Replaced`: the database has run another file with this number. Get that file
  back from version control, and put the change in a new one.
- `Unknown`: the database has tables but no record of migrations, and no file
  leaves these tables. [Databases without a record](#databases-without-a-record)
  says what to do.
- `Changed`: something else has changed the tables. The error lists the
  differences.
- `Dangling`: rows would refer to rows that the migrations have deleted.

## Trying them with rows

Many mistakes don't show in an empty table. So the tool also runs each new file
on copies of the database that have a few rows, all of them rows that the tables
allow at that point. It reports a file that

- fails,
- loses or changes a value in a column that's still there afterwards,
- leaves a row that refers to a missing one, or
- lets a table with `AUTOINCREMENT` give the number of a deleted row again.

You may know more about your rows than the schema says. If so, write it in the
file, and the tool leaves that part out:

```sql
-- skip losses: every date in the old column is one that julianday() knows
```

| comment                 | what the tool leaves out                        |
| ----------------------- | ----------------------------------------------- |
| `-- skip nulls: …`      | rows with NULL in the columns that allow it     |
| `-- skip duplicates: …` | rows that differ only in their keys             |
| `-- skip types: …`      | values of another type than their column's      |
| `-- skip losses: …`     | the search for values and numbers that are gone |
| `-- skip references: …` | the search for rows that refer to missing ones  |
| `-- skip rows: …`       | all of it, so the file only runs without rows   |

Values of another type are only tried in tables that aren't STRICT. A table
stays empty if none of the tool's rows satisfies its CHECK constraints.

The rows are made up, and so is what a function of the program gives, because
the tool can't call it. So the tool can't tell whether a conversion gives the
right result. Test that with rows of your own in a database as it once was,
which `up-to` makes:

```cinch
with-first-tables: Ref (Conn ReadWrite) -> [IO] Result Error Unit
with-first-tables db = do
  _ <-? sqlite/migrate db (sqlite/up-to 1 migrations)
  sqlite/exec-script db "INSERT INTO note (text, due) VALUES ('Water the lemon tree', '2026-12-28')"
```

## Changing a table

`ALTER TABLE` can add, rename and drop a column, and rename a table.

- A new column comes after the others, so put it there in `schema.sql` too. With
  `NOT NULL` it needs a default, and a default has to be a constant.
  `CURRENT_TIMESTAMP` isn't one.
- Before you drop a column, drop the indexes, views and triggers that use it.
  One that's a key or `UNIQUE` can't be dropped like this.

For any other change, make the table again:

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
  tables follow it.
- Its indexes and triggers go away with the old table. Make them again at the
  end.
- If a view or another table's trigger uses the table, the last statement fails.
  Drop it at the start and make it again at the end.
- Name the columns in the `INSERT`. With `SELECT *`, a change of their order
  puts values into the wrong ones. Leave out generated columns.
- A value of the wrong type fails if the new table is STRICT and the old one
  isn't, unless a `CAST` changes it.
- With `AUTOINCREMENT`, carry the last number over before the `DROP TABLE`, or
  new rows could get the numbers of deleted ones:
  `UPDATE sqlite_sequence SET seq = (SELECT seq FROM sqlite_sequence WHERE name = 'event') WHERE name = 'new_event';`

Foreign keys aren't enforced while migrations run. Otherwise `DROP TABLE` would
delete the rows in other tables that refer to it with `ON DELETE CASCADE`. This
also means that a `DELETE` in a migration leaves those rows, so delete them
there too. At the end `migrate` fails if more references lead nowhere than
before, unless the program has turned foreign keys off.

A file can't have `BEGIN`, `COMMIT`, `VACUUM` or `ATTACH`, and of the pragmas
only `user_version` and `application_id`. If a migration frees much space, the
program can run `VACUUM` when `migrate` gives that migration's name.

If a change needs Cinch code, add a column that can be NULL in a migration, and
let the program fill it wherever it's NULL. If the program stops halfway, it can
go on from there the next time.

## Going back

There's no way back from a migration. An older version of the program stops with
`Newer`, and `DROP TABLE` and `DROP COLUMN` delete their data for good. So keep
a copy from before. If `pending` gives any names, a program can save the
database with `backup` first.

Given a copy of the real database, this says what would happen to it, and
doesn't change it:

```sh
cinch-sqlite notes.json --try copy.db
```

It prints each migration with `has run` or `would run`, or the error with which
`migrate` would stop. If the SQL of a table, an index, a view or a trigger would
then differ from what the files make, it prints the first difference. `migrate`
doesn't notice another CHECK constraint, for example, or another trigger of the
same name.

## In CI

`--check` fails if the snapshot is out of date. It still accepts a change to the
newest migration, because the tool doesn't know whether that's released. The
snapshot of the last release tells it:

```sh
git show "$(git describe --tags --abbrev=0):notes.json" >released.json
cinch-sqlite notes.json --schema schema.sql --migrations migrations/*.sql \
  --statements statements.sql --released released.json --check
```

On GitHub, `actions/checkout` fetches the tags if `fetch-depth` is 0.

## Databases without a record

`migrate` keeps a record in a table of its own, `_cinch_migrations`. A program
that had no migrations until now has databases without one. Write the first file
so that it makes the tables of those databases. `cinch-sqlite --dump DATABASE`
prints their SQL.

`migrate` then recognises such a database by its tables and begins the record.
Try the files on one of each kind [with `--try`](#going-back), because the
tables can look the same to `migrate` and still have other constraints. If there
are databases from several versions, the tables of each version have to be what
one of the files leaves. In the record, `applied` is NULL for the migrations
that such a database already had, because nobody knows when they ran.
