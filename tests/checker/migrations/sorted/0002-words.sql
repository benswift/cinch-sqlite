ALTER TABLE note ADD COLUMN words TEXT;

INSERT INTO note (version, words) SELECT version, 'Out now' FROM release;
