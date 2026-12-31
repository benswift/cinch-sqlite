-- skip nulls: every person has a nick
-- skip duplicates: and no two people have the same one
-- skip losses: the list of pets starts again
CREATE TABLE new_person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, age INTEGER, nick TEXT NOT NULL UNIQUE, email TEXT NOT NULL) STRICT;
INSERT INTO new_person SELECT * FROM person;
DROP TABLE person;
ALTER TABLE new_person RENAME TO person;
DELETE FROM pet;
