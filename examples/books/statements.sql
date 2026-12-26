-- table: author

-- name: add-book
INSERT INTO book (author, title, year) VALUES (:author, :title, :year);

-- name: books-by
SELECT book.id, title, year FROM book JOIN author ON author.id = book.author
WHERE name = :author AND year >= :since ORDER BY year;

-- name: mark-read
UPDATE book SET is_read = 1 WHERE id = :id;

-- name: shelf
-- gives: name TEXT, latest INTEGER?
SELECT name, count(book.id) AS books, max(year) AS latest
FROM author LEFT JOIN book ON book.author = author.id GROUP BY author.id ORDER BY name;
