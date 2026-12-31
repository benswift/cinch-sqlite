-- There's an error in each of these, apart from the types that are marked as right. The output
-- for them is in types.txt.
-- type: people.id PersonId, person.nane Name, grown.id PersonId

-- These two are right.
-- type: person.id PersonId, pet.id PetId
-- type: Person.ID PersonId

-- Other types than those that are enforced by SQLite
-- type: person.name INTEGER, loose.size Date
-- type: person.age REAL AS Weight, pet.owner TEXT AS Bool, loose.id INTEGER AS Date

-- Types that aren't enforced by SQLite
-- type: loose.what Thing, loose.at Moment, loose.is_new Newness

-- Lists of strings. `State` has a constructor for "person row", which can't be `PersonRow`.
-- enum: pet.owner Owner, pet.name Pet, loose.word Kind, told.what What, told.is_new Type, told.id Date, folded.state Folded
-- enum: person.state State
-- type: person.before State

-- table: grown, page, loose, told, person

-- A second type with the same name, a second constructor, and a type with the name of a record
-- enum: twins.one Kind, twins.two Twin, twins.three TwinsRow
-- table: twins

-- name: two-types
SELECT 1 AS one FROM person JOIN pet ON owner = person.id WHERE pet.id = :id OR owner = :id OR person.id = :id;

-- name: two-types-by-choice
-- takes: id INTEGER
SELECT 1 AS one FROM person JOIN pet ON owner = person.id WHERE pet.id = :id OR person.id = :id;

-- name: wrong-parameters
-- takes: name Bool, age REAL AS Years, what Thing, other Thing
SELECT id FROM person WHERE name = :name AND age = :age AND :what AND coalesce(:other, :other) IS NULL;

-- name: wrong-columns
-- gives: name Bool, what Thing?, size TEXT AS Size
SELECT person.name, loose.what, loose.size FROM person JOIN loose ON loose.id = person.id;

-- name: person-one
-- row: one
SELECT id FROM person;

-- name: pet-one
-- row: one
SELECT id FROM pet;

-- name: number-one
-- row: one
-- gives: id INTEGER
SELECT id FROM person;
