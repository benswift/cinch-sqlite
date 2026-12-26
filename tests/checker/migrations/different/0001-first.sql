CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT NOT NULL) STRICT;
CREATE TABLE old_name (person INTEGER REFERENCES person, name TEXT) STRICT;
CREATE INDEX old_name_person ON old_name (person);
