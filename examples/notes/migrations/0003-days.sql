-- From here on, dates are stored as numbers of days. The type of a column can't be changed in
-- SQLite, so a new table is created.
-- skip losses: every date in the old column is valid for julianday()
CREATE TABLE new_note (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL,
  due INT
) STRICT;

INSERT INTO new_note (id, text, due)
SELECT id, text, julianday(due) - julianday('1970-01-01') FROM note;

DROP TABLE note;
ALTER TABLE new_note RENAME TO note;
