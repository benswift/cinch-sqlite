CREATE TABLE new_event (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  code BLOB NOT NULL CHECK (length(code) = 16),
  kind TEXT NOT NULL CHECK (kind IN ('birth', 'death', 'move')),
  "on" TEXT CHECK ("on" IS date("on")),
  about INTEGER REFERENCES person,
  place TEXT NOT NULL,
  weight REAL NOT NULL DEFAULT 1
) STRICT;
INSERT INTO new_event (seq, code, kind, "on", about, place) SELECT seq, code, kind, "on", about, place FROM event;
UPDATE sqlite_sequence SET seq = (SELECT seq FROM sqlite_sequence WHERE name = 'event') WHERE name = 'new_event';
DROP TABLE event;
ALTER TABLE new_event RENAME TO event;
CREATE INDEX event_about ON event (about, "on");
CREATE TABLE note (person INTEGER REFERENCES person, text TEXT NOT NULL) STRICT;
INSERT INTO note SELECT id, 'called ' || nick FROM person;
ALTER TABLE person RENAME COLUMN nick TO alias;
ALTER TABLE person DROP COLUMN age;
