-- table: reading
-- type: reading.day Date
-- enum: reading.kind Kind

-- aggregate: median(REAL) REAL?
-- aggregate: streak(Date) INTEGER
-- aggregate: weighted(value REAL, weight INTEGER) REAL? or error
-- aggregate: listed(TEXT, ANY...) TEXT
-- aggregate: count_of() INTEGER
-- aggregate: fingerprint(day Date, TEXT, REAL?, INTEGER, Kind) INTEGER AS Fingerprint
-- window: total_of(INTEGER) INTEGER
-- window: latest(Date) Date?
-- window: any_manual(Kind) Bool

-- name: add-reading
INSERT INTO reading (day, place, value, weight, kind) VALUES (:day, :place, :value, :weight, :kind);

-- name: by-place
SELECT place, median(value) AS middle, streak(day ORDER BY day) AS days, weighted(value, weight) AS mean, count_of() AS count
FROM reading GROUP BY place ORDER BY place;

-- name: overall
SELECT median(value) AS middle, streak(day ORDER BY day) AS days, total_of(weight) AS weight, latest(day) AS last, any_manual(kind) AS manual FROM reading;

-- name: places
SELECT * FROM place ORDER BY name;

-- name: scaled
SELECT median(value * :factor) FROM reading;

-- name: of-kind
SELECT total_of(weight) FILTER (WHERE kind = :kind) FROM reading;

-- name: running
SELECT id, total_of(weight) OVER (ORDER BY id) AS weight, total_of(weight) OVER (ORDER BY id ROWS 1 PRECEDING) AS lately, median(value) OVER (PARTITION BY place) AS usual
FROM reading ORDER BY id;

-- name: lists
SELECT listed(' ', place, id, value ORDER BY id) FROM reading GROUP BY kind ORDER BY kind;

-- name: prints
SELECT place, fingerprint(day, place, value, weight, kind ORDER BY id) AS print FROM reading GROUP BY place HAVING count_of() > :least ORDER BY place;
