CREATE TABLE release (
  version TEXT NOT NULL COLLATE by_number PRIMARY KEY,
  name TEXT NOT NULL
) STRICT, WITHOUT ROWID;

CREATE TABLE note (
  id INTEGER PRIMARY KEY,
  version TEXT NOT NULL REFERENCES release (version),
  words TEXT NOT NULL
) STRICT;

CREATE INDEX release_name ON release (name COLLATE loosely);

CREATE VIEW newest AS SELECT version, name FROM release ORDER BY version DESC LIMIT 1;
