CREATE TABLE new_event (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL CHECK (kind IN ('birth', 'death')),
  "on" TEXT CHECK ("on" IS date("on")),
  loud INTEGER NOT NULL CHECK (loud IN (0, 1)),
  code BLOB NOT NULL CHECK (length(code) = 16),
  about INTEGER REFERENCES person,
  place TEXT NOT NULL
) STRICT;
INSERT INTO new_event SELECT * FROM event;
DROP TABLE event;
ALTER TABLE new_event RENAME TO event;
