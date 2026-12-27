CREATE TABLE note (
  id INTEGER PRIMARY KEY,
  text TEXT NOT NULL
) STRICT;

-- What each note is about: its own words, and others that go with them
CREATE TABLE about (
  word TEXT NOT NULL,
  note INTEGER NOT NULL REFERENCES note,
  weight REAL NOT NULL,
  PRIMARY KEY (word, note)
) STRICT, WITHOUT ROWID;

-- A long text has hundreds of words that hardly count. The table is a quarter of the size without
-- them, and a search finds almost the same.
CREATE TRIGGER note_about AFTER INSERT ON note BEGIN
  INSERT INTO about (word, note, weight)
  SELECT word, new.id, weight FROM related(new.text) WHERE weight > 0.4;
END;
