-- There's an error in each of these. The output for them is in mistakes.txt.
-- table: people, loose, grown, person, my_pet, MyPet

-- name: unknown-column
SELECT id,
  nane
FROM person;

-- name: unknown-table
SELECT id FROM people;

-- name: ambiguous
SELECT name FROM person JOIN pet ON owner = person.id;

-- name: syntax
SELECT id FORM person WHERE id = 1;

-- name: computed
SELECT id, age + 1 AS next FROM person;

-- name: computed-alone
SELECT coalesce(age, name) FROM person;

-- name: always-null
SELECT id, NULL AS blank FROM person;

-- name: from-json
SELECT id, json_extract(name, '$.first') AS first FROM person;

-- name: not-strict
SELECT id, what FROM loose;

-- name: several-places
SELECT id FROM person UNION SELECT name FROM pet;

-- name: wrong-type
-- gives: id TEXT, name REAL
SELECT id, name FROM person;

-- name: impossible-type
-- gives: size TEXT, next TEXT
SELECT length(name) AS size, age + 1 AS next FROM person;

-- name: no-such-column
-- gives: nmae TEXT
SELECT name FROM person;

-- name: which-column
-- gives: TEXT
SELECT id, upper(name) AS loud FROM person;

-- name: unnamed
SELECT id, count(*) FROM person GROUP BY id;

-- name: same-name
SELECT person.id, pet.id FROM person JOIN pet ON owner = person.id;

-- name: unknown-parameter
SELECT id FROM person WHERE age * :factor > 100;

-- name: wrong-parameter
-- takes: id TEXT
SELECT name FROM person WHERE id = :id;

-- name: two-kinds
SELECT id FROM person WHERE name = :it OR age = :it;

-- name: not-null
-- takes: name TEXT?
UPDATE person SET name = :name;

-- name: no-such-parameter
-- takes: nmae TEXT
SELECT id FROM person WHERE name = :name;

-- name: numbered
SELECT id FROM person WHERE name = ? AND age = ?;

-- name: told-twice
-- takes: id INTEGER, id INTEGER?
SELECT name FROM person WHERE id = :id;

-- name: wrong-kind
-- takes: id NUMBER
SELECT name FROM person WHERE id = :id;

-- name: bytes-out
-- gives: name UTF8
SELECT name FROM person;

-- name: Not-Kebab
SELECT 1;

-- name: where
SELECT id FROM person;

-- name: two-statements
SELECT id FROM person; SELECT id FROM pet;

-- name: a-setting
PRAGMA user_version;

-- name: nothing

-- name: person-row
-- row: person
SELECT id, name FROM person;

-- The rows of the next three differ from those of the first in a type, in whether a column can
-- be NULL, and in a name.
-- name: titled
-- row: titled
SELECT id, name FROM person;

-- name: titled-otherwise
-- row: titled
SELECT id, id AS name FROM person;

-- name: titled-or-not
-- row: titled
-- gives: name TEXT?
SELECT id, name FROM person;

-- name: titled-by-number
-- row: titled
SELECT id AS number, name FROM person;

-- name: odd-row
-- row: 2 people
SELECT id, name FROM person;

-- name: once
SELECT id FROM person;

-- name: once
SELECT id FROM pet;

-- name: person-table
SELECT id FROM person;
