-- For the programs in tests/refuse
CREATE TABLE author (id INTEGER PRIMARY KEY, name TEXT NOT NULL) STRICT;

CREATE TABLE book (
  id INTEGER PRIMARY KEY,
  author INTEGER NOT NULL REFERENCES author,
  state TEXT NOT NULL CHECK (state IN ('on shelf', 'lent'))
) STRICT;
