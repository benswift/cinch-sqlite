-- table: post
-- type: post.id PostId, post.posted DateTime
-- enum: post.state State

-- function: slug(title TEXT) TEXT
-- function: or_else(TEXT?, TEXT) TEXT
-- function: word_count(TEXT) INTEGER
-- function: half(REAL) REAL
-- function: reversed(BLOB) BLOB
-- function: is_long(TEXT, INTEGER) Bool
-- function: next_day(Date) Date?
-- function: other_state(State) State
-- function: after(INTEGER AS PostId) INTEGER AS PostId?
-- function: joined(TEXT, ANY...) TEXT
-- function: checked(TEXT) TEXT or error
-- function: counted_up() [IO] INTEGER
-- function: fetched(TEXT) [IO] TEXT? or error
-- function: whatever(ANY) ANY
-- function: regexp(TEXT, TEXT) Bool

-- name: add-post
INSERT INTO post (title, body) VALUES (:title, :body);

-- name: by-slug
SELECT id, title FROM post WHERE slug(title) = :slug;

-- name: named-posts
SELECT * FROM named ORDER BY id;

-- name: of-each
SELECT word_count(body) AS words, is_long(title, :length) AS long, other_state(state) AS other, after(id) AS next, half(3) AS half, counted_up() AS number
FROM post ORDER BY id;

-- name: tomorrow
SELECT next_day(:day);

-- name: reversed-bytes
SELECT reversed(:bytes);

-- name: joined-up
SELECT joined(' ', title, id, body, 2.5) FROM post ORDER BY id;

-- name: checked-text
SELECT checked(:text);

-- name: page
SELECT fetched(:address);

-- name: same
-- gives: ANY
SELECT whatever(:value);

-- name: matching
SELECT id FROM post WHERE title REGEXP :pattern ORDER BY id;
