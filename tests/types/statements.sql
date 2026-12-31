-- type: author.id AuthorId, author.born Date, author.joined DateTime
-- type: book.id BookId, book.title Title, book.genres Genres, book.rating Stars, book.extra Extra
-- type: loan.since Date
-- enum: book.state State
-- enum: visit.mood Mood

-- Columns whose types aren't enforced by SQLite
-- type: visit.reader INTEGER AS AuthorId, visit.day TEXT AS Date, visit.was_late Bool, visit.note TEXT

-- table: author, book, loan, reminder, visit

-- name: books
-- row: book
SELECT * FROM book ORDER BY title;

-- name: books-by
SELECT book.id, title, was, is_read, name AS author FROM book JOIN author ON author.id = book.author
WHERE author.id = :author AND state = :state AND NOT is_read = :unread ORDER BY title;

-- name: states
SELECT DISTINCT state FROM book ORDER BY state;

-- name: is-lent
SELECT EXISTS (SELECT 1 FROM loan WHERE book = :book);

-- name: lend
UPDATE book SET state = 'lent-out', genres = :genres, extra = :extra WHERE id = :id;

-- Calculated values have plain types again, unless another type is declared.
-- name: summary
-- gives: first_day Date?, name TEXT
SELECT max(rating) AS best, max(rating) + 1 AS more, genres | 1 AS bits, date(min(joined)) AS first_day, name, author.id AS author, max(joined) AS latest
FROM book JOIN author ON author.id = book.author;

-- name: born-after
SELECT name FROM author WHERE born > :day OR (:day IS NULL AND born IS NULL) ORDER BY name;

-- name: later
-- takes: first DateTime
-- gives: DateTime
SELECT datetime(:first, '+36 hours');

-- name: reminders
SELECT who, about FROM reminder;

-- name: how-they-feel
SELECT mood, coalesce(mood, 'bad') AS surely, was_late FROM visit WHERE reader = :reader;

-- There's no custom type in either of these.
-- name: note-authors
SELECT author FROM note;

-- name: first-holds
SELECT id FROM hold WHERE is_first = :first;
