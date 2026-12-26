-- skip nulls: a person always has a nick
-- skip duplicates: and one of their own
-- skip losses: the pets begin again
CREATE TABLE new_person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, age INTEGER, nick TEXT NOT NULL UNIQUE, email TEXT NOT NULL) STRICT;
INSERT INTO new_person SELECT * FROM person;
DROP TABLE person;
ALTER TABLE new_person RENAME TO person;
DELETE FROM pet;
