-- The schema has a view that calls a function which no file declares.

-- name: titles
SELECT title FROM post;
