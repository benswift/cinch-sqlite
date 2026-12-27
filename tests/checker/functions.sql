-- Each of these is wrong in how it uses functions of the program. functions.txt has what the
-- tool says of them.
-- type: post.id PostId
-- enum: post.state State

-- function: slug(title TEXT) TEXT
-- function: half(REAL) REAL
-- function: joined(TEXT, ANY...) TEXT
-- function: after(INTEGER AS PostId) INTEGER AS PostId?
-- function: other_state(State) State
-- function: next_day(Date) Date?
-- function: loud(TEXT) [IO] TEXT
-- function: regexp(TEXT, TEXT) Bool

-- name: another-class
SELECT slug(id) AS slug, half(title) AS half FROM post;

-- name: a-literal-of-another-class
SELECT slug(5) AS slug, half(5) AS half, next_day(2.5) AS day FROM post;

-- name: another-type
SELECT after(5) AS after, after(length(title)) AS second, other_state(title) AS other, next_day(state) AS day FROM post;

-- name: too-few
SELECT joined() FROM post;

-- name: too-many
SELECT slug(title, body) FROM post;

-- name: not-there
SELECT sluggish(title) FROM post;

-- name: a-parameter-of-two-types
SELECT slug(:x) FROM post WHERE id = :x;

-- name: a-parameter-of-another-class
-- takes: title INTEGER?
SELECT slug(:title);

-- name: right
-- takes: title TEXT?
SELECT slug(:title) AS a, joined('-') AS b, joined('-', 1, NULL) AS c, after(id) AS d, half(id) AS e
FROM post WHERE title REGEXP 'a' AND NOT id IS after(id);

-- name: an-operator
SELECT id FROM post WHERE id REGEXP 5;

-- name: in-a-filter
SELECT count(*) FILTER (WHERE slug(id) = 'x') FROM post;

-- name: in-a-change
UPDATE post SET title = slug(id), body = half(1) WHERE slug(state) = 5;
