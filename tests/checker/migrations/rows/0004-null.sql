CREATE TABLE new_person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, age INTEGER, email TEXT, nick TEXT);
INSERT INTO new_person SELECT id, name, age, email, name FROM person;
DROP TABLE person;
ALTER TABLE new_person RENAME TO person;
