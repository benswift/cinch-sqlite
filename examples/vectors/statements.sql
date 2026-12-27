-- function: embed(text TEXT) BLOB
-- function: similarity(a BLOB, b BLOB) REAL or error

-- name: add-note
INSERT INTO note (text) VALUES (:text);

-- name: closest
SELECT text, similarity(vector, embed(:question)) AS score
FROM note
WHERE score > 0.15
ORDER BY score DESC
LIMIT :most;
