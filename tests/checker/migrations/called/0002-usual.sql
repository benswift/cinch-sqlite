CREATE TABLE usual (
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL,
  seconds REAL,
  lately REAL
) STRICT;

INSERT INTO usual
SELECT id, slug(place), middle(seconds) OVER (PARTITION BY place), mean(seconds) OVER (ORDER BY id ROWS 1 PRECEDING) FROM visit;

CREATE TABLE word (
  visit INTEGER NOT NULL REFERENCES visit (id),
  word TEXT NOT NULL,
  first INTEGER NOT NULL,
  PRIMARY KEY (visit, word)
) STRICT, WITHOUT ROWID;

INSERT INTO word SELECT visit.id, w.word, min(w.position) FROM visit JOIN words(visit.place) AS w GROUP BY visit.id, w.word;
