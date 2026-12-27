CREATE TABLE post (id INTEGER PRIMARY KEY, title TEXT NOT NULL) STRICT;

CREATE VIEW titled AS SELECT id, Slug(title) AS slug
  FROM post;

CREATE VIEW sorted AS SELECT id
  FROM post ORDER BY title COLLATE "By_Number";

CREATE VIEW IF NOT EXISTS main.misspelt AS SELECT tilte FROM post;

CREATE VIEW "of nothing" AS SELECT id FROM posts;

CREATE VIEW right AS SELECT id, title FROM post;
