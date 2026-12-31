-- The schema contains calls of functions that aren't declared in any file.

-- name: slugs
SELECT slug(title) FROM post;
