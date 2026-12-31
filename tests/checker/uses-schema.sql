-- Statements that are valid in a schema in SQLite, but can't be run.
CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT NOT NULL) STRICT;
CREATE TABLE pet (id INTEGER PRIMARY KEY, owner INTEGER NOT NULL REFERENCES people (id)) STRICT;
CREATE TABLE toy (id INTEGER PRIMARY KEY, name TEXT REFERENCES person (name)) STRICT;
CREATE TABLE plain (id INTEGER PRIMARY KEY) STRICT;
CREATE VIEW named AS SELECT id, name FROM person;

CREATE TRIGGER IF NOT EXISTS plain_added AFTER INSERT ON plain BEGIN
  INSERT INTO log VALUES (new.id);
END;

CREATE TRIGGER plain_changed AFTER UPDATE OF id ON plain BEGIN
  DELETE FROM plain WHERE nmae = 'x';
END;

CREATE TRIGGER "Named Added" INSTEAD OF INSERT ON named BEGIN
  INSERT INTO plain (nme) VALUES (new.name);
END;

CREATE TRIGGER named_gone INSTEAD OF DELETE ON named BEGIN
  SELECT slug(old.name);
END;

CREATE TRIGGER named_changed INSTEAD OF UPDATE ON named BEGIN
  SELECT new.name = old.name COLLATE strange;
END;
