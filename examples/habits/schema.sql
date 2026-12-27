-- The days on which somebody did something.
CREATE TABLE habit (
  name TEXT NOT NULL,
  day TEXT NOT NULL,
  PRIMARY KEY (name, day)
) STRICT, WITHOUT ROWID;
