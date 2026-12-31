-- Statements in which application-defined aggregates are used in a wrong way. The output for
-- them is in groups.txt.

-- aggregate: middle(REAL) REAL?
-- aggregate: joined(TEXT, ANY...) TEXT
-- window: total_of(INTEGER) INTEGER
-- function: slug(TEXT) TEXT

-- name: moving
SELECT id, middle(size) OVER (ORDER BY id ROWS 1 PRECEDING) AS size, total_of(id) OVER (ORDER BY id ROWS 1 PRECEDING) AS total FROM post;

-- name: moving-in-a-view
SELECT size FROM lately;

-- name: moving-in-a-trigger
INSERT INTO post (title) VALUES (:title);

-- name: to-the-end
SELECT joined(title) OVER (ORDER BY id ROWS BETWEEN CURRENT ROW AND UNBOUNDED FOLLOWING) FROM post;

-- name: a-window-of-a-function
SELECT slug(title) OVER () FROM post;

-- name: in-a-condition
SELECT id FROM post WHERE middle(size) > 1;

-- name: of-a-text
SELECT middle(title) FROM post;

-- name: without-its-first-argument
SELECT joined() FROM post;

-- name: too-many
SELECT middle(size, 2) FROM post;

-- name: a-type-that-it-does-not-give
-- gives: TEXT
SELECT middle(size) FROM post;

-- name: a-parameter-of-another-type
-- takes: TEXT
SELECT middle(:size) FROM post;

-- name: unknown
SELECT most_common(title) FROM post;
