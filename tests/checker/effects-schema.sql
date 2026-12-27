CREATE TABLE post (
  id INTEGER PRIMARY KEY,
  title TEXT NOT NULL,
  loud TEXT AS (loud(title)),
  number INTEGER DEFAULT (LOUD ('a'))
) STRICT;

CREATE INDEX post_loud ON post (loud);

CREATE VIEW louder AS SELECT id, "loud"(slug(title)) AS name FROM post;
CREATE TRIGGER shouts AFTER INSERT ON post BEGIN
  UPDATE post SET title = 'x';
  UPDATE post SET title = loud(new.title);
END;

CREATE VIEW lines AS SELECT line FROM lines_at('a', 1);
