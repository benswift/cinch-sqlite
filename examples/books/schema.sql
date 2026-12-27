CREATE TABLE author (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL UNIQUE,
  born INT
) STRICT;

CREATE TABLE book (
  id INTEGER PRIMARY KEY,
  author INT NOT NULL REFERENCES author,
  title TEXT NOT NULL,
  year INT NOT NULL,
  state TEXT NOT NULL DEFAULT 'unread' CHECK (state IN ('unread', 'started', 'read'))
) STRICT;
