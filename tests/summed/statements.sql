-- aggregate: middle(REAL) REAL?
-- window: total_of(INTEGER) INTEGER

-- name: usual
SELECT middle(seconds) AS seconds, total_of(pages) AS pages FROM visit;
