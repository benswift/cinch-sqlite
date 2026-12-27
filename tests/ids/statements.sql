-- type: author.id AuthorId, book.id BookId
-- enum: book.state State

-- name: books-by
SELECT id FROM book WHERE author = :author ORDER BY id;

-- name: state-of
SELECT state FROM book WHERE id = :id;
