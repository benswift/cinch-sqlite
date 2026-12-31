-- table: thing, person, friendship
-- table: note, language

-- name: add-thing
INSERT INTO thing (whole, fraction, words, raw, anything, maybe_whole, maybe_fraction, maybe_words, maybe_raw, maybe_anything)
VALUES (:whole, :fraction, :words, :raw, :anything, :maybe_whole, :maybe_fraction, :maybe_words, :maybe_raw, :maybe_anything)
RETURNING id;

-- The columns are the same as in the table, so its record is used.
-- name: things
-- row: thing
SELECT * FROM thing ORDER BY id;

-- name: add-words
-- takes: words UTF8
INSERT INTO thing (whole, fraction, words, raw, anything) VALUES (0, 0, :words, x'', 0);

-- name: words-of
SELECT words FROM thing WHERE id = ?;

-- name: maybe-words-of
SELECT maybe_words FROM thing WHERE id = :id;

-- name: having-anything
SELECT count(*) FROM thing WHERE anything = :anything;

-- Columns with other types than in the table, and names that aren't identifiers
-- name: retyped
-- gives: anything INTEGER, whole REAL, words ANY
SELECT anything, whole, words, id AS "row number", maybe_whole AS "maybe-whole" FROM thing WHERE id = ?;

-- One parameter that's used twice
-- name: called
-- row: called
SELECT id, name FROM person WHERE name = :name OR nick = :name ORDER BY id;

-- name: youngest
-- row: called
SELECT id, name FROM person ORDER BY born DESC, id LIMIT :most;

-- name: with-nick
SELECT id FROM person WHERE nick IS :nick ORDER BY id;

-- name: has-friends
SELECT EXISTS (SELECT 1 FROM friendship WHERE person = :person);

-- name: friend-names
SELECT person.name, (SELECT group_concat(other.name, ', ' ORDER BY other.name) FROM friendship JOIN person AS other ON other.id = friend WHERE friendship.person = person.id) AS names
FROM person ORDER BY person.id;

-- name: rename
UPDATE person SET name = :name, nick = :nick WHERE id = :id;

-- name: name-language
REPLACE INTO language (code, name) VALUES (:code, :name);

-- NULL stands for any name. The first page is 1.
-- name: named-page
SELECT id FROM person WHERE :name IS NULL OR name = :name ORDER BY id LIMIT :size OFFSET (:page - 1) * :size;

-- The types of the columns depend on the values of the parameters.
-- name: calculated
SELECT :words || '!' AS loud, fraction * :factor AS scaled, :whole % 10 AS digit FROM thing WHERE id = :id;

-- name: small-numbers
VALUES (1), (2), (3);

-- name: friends-of-friends
WITH near (id) AS (SELECT friend FROM friendship WHERE person = :person)
SELECT DISTINCT person.name FROM near JOIN friendship ON friendship.person = near.id JOIN person ON person.id = friend ORDER BY 1;

-- name: forget-everybody
DELETE FROM person;

-- name: loosely
-- takes: what ANY
-- gives: what ANY
INSERT INTO loose (what) VALUES (:what) RETURNING id, what;

-- name: average-age
SELECT avg(:now - born) FROM person;

-- name: add-page
-- takes: title TEXT, body TEXT
INSERT INTO page (title, body) VALUES (:title, :body);

-- name: pages-about
-- gives: title TEXT, found TEXT
SELECT rowid, title, snippet(page, 1, '[', ']', '…', 5) AS found FROM page WHERE page MATCH :words ORDER BY rank;
