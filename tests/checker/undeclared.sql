-- The schema calls functions that no file declares.

-- name: slugs
SELECT slug(title) FROM post;
