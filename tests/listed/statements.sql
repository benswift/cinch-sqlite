-- table: note
-- function: split(text TEXT, separator TEXT) TABLE (part TEXT, position INTEGER)
-- function: words(text TEXT) TABLE (word TEXT)
-- function: rated(mood TEXT AS Mood, from REAL?) TABLE (mood TEXT AS Mood, day TEXT AS Date?, score REAL, raw ANY, done INTEGER AS Bool) or error
-- function: files(folder TEXT) [IO] TABLE (name TEXT, size INTEGER) or error
-- function: now() [IO] TABLE (seconds INTEGER)

-- name: tags
SELECT tag, count(*) AS notes FROM tag GROUP BY tag ORDER BY tag;

-- name: parts
-- row: split
SELECT * FROM split(:text, :separator);

-- name: notes-with
SELECT id, word FROM word_in WHERE word NOT IN words(:without) ORDER BY id, word;

-- name: first-tag
SELECT note.id, s.part, s.rowid AS at FROM note LEFT JOIN split(note.tags, ' ') AS s ON s.position = 1 ORDER BY note.id;

-- name: as-rated
SELECT * FROM rated(:mood, :since);

-- name: in-folder
SELECT sum(size) AS size, count(*) AS files FROM files(:folder);

-- name: ticks
SELECT seconds FROM now();
