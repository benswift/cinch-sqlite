-- A date is a number of days from here on. SQLite can't change the type of a column, so this
-- makes a new table.
-- skip losses: every date in the old column is one that julianday() knows
CREATE TABLE new_note (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL,
  due INT
) STRICT;

INSERT INTO new_note (id, text, due)
SELECT id, text, julianday(due) - julianday('1970-01-01') FROM note;

DROP TABLE note;
ALTER TABLE new_note RENAME TO note;
