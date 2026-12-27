CREATE TABLE post (id INTEGER PRIMARY KEY, title TEXT NOT NULL) STRICT;

-- SQLite takes this, and has an error when something reads the view.
CREATE VIEW titled AS SELECT id, Slug(title) AS slug
  FROM post;
