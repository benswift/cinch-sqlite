CREATE TABLE person (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  age INT,
  state TEXT NOT NULL CHECK (state IN ('new', 'person row', 'gone')),
  before TEXT CHECK (before IN ('new', 'gone', 'other'))
) STRICT;
CREATE TABLE pet (id INTEGER PRIMARY KEY, owner INT NOT NULL REFERENCES person, name TEXT NOT NULL) STRICT;
CREATE TABLE loose (
  id INTEGER PRIMARY KEY,
  what TEXT,
  at DATETIME,
  size CHECK (typeof(size) IN ('integer', 'real')),
  is_new INTEGER CHECK (is_new IN (0, 1)),
  word TEXT CHECK (word IN ('a', 'b'))
);
CREATE TABLE told (id INTEGER PRIMARY KEY, what TEXT, is_new INTEGER);
CREATE TABLE folded (id INTEGER PRIMARY KEY, state TEXT COLLATE NOCASE CHECK (state IN ('new', 'gone'))) STRICT;
CREATE VIEW grown AS SELECT * FROM person WHERE age > 17;
CREATE VIRTUAL TABLE page USING fts5 (title);
CREATE TABLE twins (
  id INTEGER PRIMARY KEY,
  one TEXT CHECK (one IN ('x', 'new')),
  two TEXT CHECK (two IN ('X', 'x', 'y')),
  three TEXT CHECK (three = 'z')
) STRICT;
