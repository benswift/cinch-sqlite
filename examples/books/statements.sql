-- table: author
-- type: author.id AuthorId, book.id BookId
-- enum: book.state State

-- name: add-book
INSERT INTO book (author, title, year) VALUES (:author, :title, :year);

-- name: books-by
SELECT book.id, title, state FROM book JOIN author ON author.id = book.author
WHERE name = :author AND year >= :since ORDER BY year;

-- name: set-state
UPDATE book SET state = :state WHERE id = :id;

-- name: shelf
SELECT name, count(book.id) AS books, max(year) AS latest
FROM author LEFT JOIN book ON book.author = author.id GROUP BY author.id ORDER BY name;
