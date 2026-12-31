CREATE TABLE note (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL
) STRICT;

-- The words for each note: those in the text, and related ones
CREATE TABLE about (
  word TEXT NOT NULL,
  note INTEGER NOT NULL REFERENCES note,
  weight REAL NOT NULL,
  PRIMARY KEY (word, note)
) STRICT, WITHOUT ROWID;

-- For a long text, there are hundreds of words with a low weight. Without them, the table is a
-- quarter of the size, and the results of a search are almost the same.
CREATE TRIGGER note_about AFTER INSERT ON note BEGIN
  INSERT INTO about (word, note, weight)
  SELECT word, new.id, weight FROM related(new.text) WHERE weight > 0.4;
END;
