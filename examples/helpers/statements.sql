-- table: release

-- collation: by_number

-- name: since
SELECT version FROM release WHERE version >= :version ORDER BY version;

-- aggregate: median(REAL) REAL?

-- name: usual-time
SELECT format('%.1f seconds', median(seconds)) FROM release;

-- function: split(text TEXT, separator TEXT) TABLE (part TEXT)

-- name: changes
SELECT part, count(*) AS releases
FROM release, split(changed, ', ')
GROUP BY part
ORDER BY releases DESC, part;
