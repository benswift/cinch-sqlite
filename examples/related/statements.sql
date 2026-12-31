-- function: related(text TEXT) TABLE (word TEXT, weight REAL)
-- function: asked(question TEXT) TABLE (word TEXT, weight REAL)

-- name: add-note
INSERT INTO note (text) VALUES (:text);

-- Words such as "the" have a low weight and are in most notes, so the search is faster without them
-- name: closest
SELECT note.text, group_concat(about.word, ', ' ORDER BY about.word) AS words
FROM asked(:question) AS asked
JOIN about ON about.word = asked.word
JOIN note ON note.id = about.note
WHERE asked.weight > 0.1
GROUP BY note.id
ORDER BY sum(asked.weight * about.weight) DESC
LIMIT :most;
