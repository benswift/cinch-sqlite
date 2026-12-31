-- Every type of column, with and without NOT NULL
CREATE TABLE thing (
  id INTEGER PRIMARY KEY,
  whole INT NOT NULL,
  fraction REAL NOT NULL,
  words TEXT NOT NULL,
  raw BLOB NOT NULL,
  anything ANY NOT NULL,
  maybe_whole INT,
  maybe_fraction REAL,
  maybe_words TEXT,
  maybe_raw BLOB,
  maybe_anything ANY
) STRICT;

-- Defaults, a generated column, and names that aren't valid in Cinch
CREATE TABLE person (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  nick TEXT,
  born INT NOT NULL DEFAULT 1970,
  "where" TEXT DEFAULT 'home',
  line_2 TEXT,
  "an ""odd"" name" INT,
  initial TEXT AS (substr(name, 1, 1)) NOT NULL
) STRICT;

CREATE TABLE friendship (
  since INT,
  person INT NOT NULL REFERENCES person ON DELETE CASCADE,
  friend INT NOT NULL REFERENCES person ON DELETE CASCADE,
  PRIMARY KEY (person, friend)
) STRICT, WITHOUT ROWID;

CREATE TABLE note (body TEXT NOT NULL DEFAULT 'empty', at INT DEFAULT 5) STRICT;

CREATE TABLE language (code TEXT PRIMARY KEY COLLATE NOCASE, name TEXT NOT NULL) STRICT;

CREATE TABLE loose (id INTEGER PRIMARY KEY, what);

CREATE VIRTUAL TABLE page USING fts5 (title, body);

INSERT INTO language VALUES ('en', 'English'), ('de', 'German');
