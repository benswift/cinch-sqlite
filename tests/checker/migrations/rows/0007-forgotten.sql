CREATE TABLE new_person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, age INTEGER, email TEXT, nick TEXT) STRICT;
INSERT INTO new_person (id, name, age, nick) SELECT id, name, age, nick FROM person;
DROP TABLE person;
ALTER TABLE new_person RENAME TO person;
