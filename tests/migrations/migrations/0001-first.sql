-- The first version stored years as text
CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT NOT NULL, born TEXT);

CREATE TABLE pet (
  id INTEGER PRIMARY KEY,
  owner INTEGER NOT NULL REFERENCES person ON DELETE CASCADE,
  name TEXT NOT NULL
) STRICT;

CREATE INDEX pet_owner ON pet (owner);
