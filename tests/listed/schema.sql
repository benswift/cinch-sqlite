CREATE TABLE note (
  id INTEGER PRIMARY KEY,
  body TEXT NOT NULL,
  tags TEXT
) STRICT;

CREATE TABLE tag (
  note INTEGER NOT NULL REFERENCES note (id),
  tag TEXT NOT NULL,
  PRIMARY KEY (note, tag)
) STRICT, WITHOUT ROWID;

CREATE TRIGGER note_tags AFTER INSERT ON note BEGIN
  INSERT INTO tag SELECT new.id, part FROM split(new.tags, ' ') WHERE true ON CONFLICT DO NOTHING;
END;

CREATE VIEW word_in AS SELECT note.id, word.word FROM note, words(note.body) AS word;
