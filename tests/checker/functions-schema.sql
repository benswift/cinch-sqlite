CREATE TABLE post (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  body TEXT,
  state TEXT NOT NULL CHECK (state IN ('draft', 'live'))
) STRICT;

CREATE INDEX post_slug ON post (slug(title));
