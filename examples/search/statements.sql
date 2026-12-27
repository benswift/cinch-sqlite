-- table: document

-- function: word_count(body TEXT) INTEGER
-- function: score(count INTEGER, length INTEGER, average REAL, documents INTEGER, with_word INTEGER) REAL

-- name: add-word
INSERT INTO posting (word, document, count) VALUES (:word, :document, 1)
ON CONFLICT (word, document) DO UPDATE SET count = count + 1;

-- name: search
WITH
  asked (word, documents) AS (
    SELECT value, (SELECT count(*) FROM posting WHERE word = value) FROM json_each(:words)
  ),
  everything (documents, average) AS (SELECT count(*), avg(length) FROM document),
  ranked (document, score) AS (
    SELECT document.id, total(score(count, length, average, everything.documents, asked.documents))
    FROM everything, asked JOIN posting USING (word) JOIN document ON document.id = document
    GROUP BY document.id
  )
SELECT title, format('%.3f', score) AS score
FROM ranked JOIN document ON id = document ORDER BY ranked.score DESC, title LIMIT :most;
