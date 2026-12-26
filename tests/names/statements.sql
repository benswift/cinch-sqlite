-- Names that the prelude, the library or the code around a statement uses as well
-- table: reserved, io

-- name: map
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: filter
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: bind
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: ok
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: some
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: list
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: row
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: value
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: values
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: text
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: integer
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: nullable
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: query
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: exec
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: insert
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: put
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: put-set
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: positional
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: encode
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: decode
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: sql
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: columns
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: statement
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: or-null
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: matches
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: from-key
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: from-new
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: given
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: v0
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: string
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: error
SELECT value, given FROM io WHERE map = :map AND value = :value;

-- name: private
SELECT _private, value FROM io WHERE _private IS :_private;
