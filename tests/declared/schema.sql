CREATE TABLE post (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT,
  posted TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
  state TEXT NOT NULL DEFAULT 'draft' CHECK (state IN ('draft', 'live')),
  slug TEXT NOT NULL AS (slug(title)) STORED
) STRICT;

CREATE UNIQUE INDEX post_slug ON post (slug(title));

CREATE VIEW named AS SELECT id, slug(title) AS name, or_else(body, title) AS text FROM post;
