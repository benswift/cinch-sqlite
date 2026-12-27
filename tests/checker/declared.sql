-- Functions that can't be declared like this. declared.txt has what the tool says of them.

-- function: lower(TEXT) TEXT
-- function: JSON(TEXT) TEXT
-- function: slug(TEXT) TEXT
-- function: Slug(TEXT, TEXT) TEXT
-- function: to_day(Day) TEXT
-- function: from_day(TEXT) Day?
-- function: is_day(Date) Bool
-- function: _is_day(Date) Bool
-- function: half REAL
-- aggregate: middle REAL
-- aggregate: noted(TEXT) [IO] TEXT
-- window: wide(TEXT, TEXT, TEXT, TEXT, TEXT, ANY...) TEXT
-- window: total(REAL) REAL
-- aggregate: half_day(TEXT) TEXT
-- function: half_day(TEXT) TEXT
-- collation: NoCase
-- collation: slug
-- collation: by_number(TEXT, TEXT)
-- collation:

-- name: one
SELECT nothing FROM post;
