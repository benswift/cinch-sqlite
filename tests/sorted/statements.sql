-- table: release, note
-- collation: by_number
-- collation: loosely

-- name: in-order
SELECT version FROM release ORDER BY version;

-- name: since
SELECT version FROM release WHERE version >= :version ORDER BY version DESC;

-- name: release-of
SELECT version, name FROM release WHERE version = :version;

-- name: last
SELECT version FROM newest;

-- name: greatest
SELECT max(version) AS version, max(version COLLATE BINARY) AS by_bytes FROM release;

-- name: called
SELECT version FROM release WHERE name = :name COLLATE loosely;

-- name: names
SELECT count(*) AS releases, min(name COLLATE BINARY) AS name FROM release GROUP BY name COLLATE loosely ORDER BY name COLLATE loosely;
