CREATE TABLE author (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  born TEXT,
  joined TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
) STRICT;

CREATE TABLE book (
  id BLOB PRIMARY KEY NOT NULL,
  title TEXT NOT NULL,
  author INTEGER REFERENCES author,
  state TEXT NOT NULL DEFAULT 'on shelf' CHECK (state IN ('on shelf', 'lent-out', 'lost')),
  was INTEGER CHECK (was IN (0, 1)),
  is_read INTEGER NOT NULL DEFAULT 0 CHECK (is_read IN (0, 1)),
  genres INTEGER NOT NULL DEFAULT 0,
  rating REAL,
  extra ANY
) STRICT;

CREATE TABLE loan (
  book BLOB NOT NULL REFERENCES book (id),
  reader INTEGER NOT NULL REFERENCES author,
  since TEXT NOT NULL,
  PRIMARY KEY (reader, book)
) STRICT, WITHOUT ROWID;

-- The types of these two are those of the keys of book and author, by way of loan.
CREATE TABLE reminder (
  id INTEGER PRIMARY KEY,
  who INTEGER NOT NULL,
  about BLOB NOT NULL,
  FOREIGN KEY (who, about) REFERENCES loan
) STRICT;

-- The ID of an author, stored as TEXT here. In a comparison, it's converted to an INTEGER.
CREATE TABLE note (id INTEGER PRIMARY KEY, author TEXT NOT NULL REFERENCES author) STRICT;

-- Most of these can contain any value.
CREATE TABLE visit (
  id INTEGER PRIMARY KEY,
  reader INTEGER REFERENCES author (id),
  day DATE NOT NULL,
  was_late BOOLEAN,
  mood TEXT CHECK (mood IN ('good', 'bad', '1st', 'None', 'lost')),
  note
);

CREATE TABLE hold (id INTEGER PRIMARY KEY, is_first INTEGER CHECK (is_first IN (0, 1)));
