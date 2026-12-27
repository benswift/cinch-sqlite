CREATE TABLE document (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT NOT NULL,
  length INTEGER NOT NULL AS (word_count(body)) STORED
) STRICT;

-- How often each word is in each document
CREATE TABLE posting (
  word TEXT NOT NULL,
  document INTEGER NOT NULL REFERENCES document ON DELETE CASCADE,
  count INTEGER NOT NULL,
  PRIMARY KEY (word, document)
) STRICT, WITHOUT ROWID;
