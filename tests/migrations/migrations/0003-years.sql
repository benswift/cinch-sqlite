-- The type of a column can't be changed in SQLite, so the table is created again
-- skip types: only strings were stored
-- skip losses: and those in born are all years
CREATE TABLE new_person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, born INTEGER, nick TEXT) STRICT;

INSERT INTO new_person (id, name, born, nick)
SELECT id, name, CAST(born AS INTEGER), nick FROM person;

DROP TABLE person;

ALTER TABLE new_person RENAME TO person;
