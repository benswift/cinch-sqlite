-- table: note
-- type: note.due Day

-- name: tag-note
INSERT INTO tag (note, name) VALUES (:note, :name);

-- name: tagged
SELECT text, due FROM note JOIN tag ON tag.note = note.id WHERE name = :name ORDER BY due;
