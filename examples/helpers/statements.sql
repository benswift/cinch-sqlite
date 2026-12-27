-- table: release

-- collation: by_number

-- name: since
SELECT version FROM release WHERE version >= :version ORDER BY version;

-- aggregate: median(REAL) REAL?

-- name: usual-time
SELECT format('%.1f seconds', median(seconds)) FROM release;
