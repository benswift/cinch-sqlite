CREATE TABLE person (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  age INTEGER CHECK (age > 0)
) STRICT;

CREATE INDEX person_name ON person (name);

CREATE VIEW grown AS SELECT name FROM person WHERE age > 17;
