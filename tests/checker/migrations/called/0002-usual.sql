CREATE TABLE usual (
  id INTEGER PRIMARY KEY,
  slug TEXT NOT NULL,
  seconds REAL,
  lately REAL
) STRICT;

INSERT INTO usual
SELECT id, slug(place), middle(seconds) OVER (PARTITION BY place), mean(seconds) OVER (ORDER BY id ROWS 1 PRECEDING) FROM visit;
