PRAGMA user_version = 3;
PRAGMA foreign_keys = OFF;
PRAGMA journal_mode = WAL;
begin;
CREATE TABLE person (id INTEGER PRIMARY KEY, name TEXT) STRICT;
CREATE TEMP TRIGGER trimmed AFTER INSERT ON person
BEGIN
  UPDATE person SET name = CASE WHEN name = '' THEN NULL ELSE trim(name) END;
  DELETE FROM person WHERE name = 'COMMIT; ROLLBACK';
END;
COMMIT;
/* not here */ VACUUM; ATTACH 'other.db' AS other;
