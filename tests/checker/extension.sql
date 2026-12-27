-- The statements of an extension, which has no schema

-- function: split(text TEXT, separator TEXT) TABLE (part TEXT)

-- name: parts
SELECT part FROM split(:text, ', ');

-- name: elsewhere
SELECT part FROM word;
