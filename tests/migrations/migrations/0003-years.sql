-- SQLite can't change the type of a column, so this makes the table again
-- skip types: the program has only written text
-- skip losses: and only years as born
CREATE TABLE new_person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, born INTEGER, nick TEXT) STRICT;

INSERT INTO new_person (id, name, born, nick)
SELECT id, name, CAST(born AS INTEGER), nick FROM person;

DROP TABLE person;

ALTER TABLE new_person RENAME TO person;
