CREATE TABLE reading (
  id INTEGER PRIMARY KEY,
  day TEXT NOT NULL,
  place TEXT NOT NULL,
  value REAL,
  weight INTEGER NOT NULL DEFAULT 1,
  kind TEXT NOT NULL DEFAULT 'auto' CHECK (kind IN ('auto', 'manual'))
) STRICT;

CREATE VIEW place AS SELECT place AS name, median(value) AS middle, streak(day ORDER BY day) AS days FROM reading GROUP BY place;
