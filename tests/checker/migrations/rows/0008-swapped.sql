CREATE TABLE new_person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, age INTEGER, nick TEXT, email TEXT) STRICT;
INSERT INTO new_person SELECT * FROM person;
DROP TABLE person;
ALTER TABLE new_person RENAME TO person;
