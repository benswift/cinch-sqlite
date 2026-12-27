CREATE TABLE new (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  slug TEXT NOT NULL CHECK (slug NOT GLOB '*[^a-z-]*')
) STRICT;

INSERT INTO new SELECT id, coalesce(title, ''), coalesce(slug(title), id) FROM post;
DROP TABLE post;
ALTER TABLE new RENAME TO post;
