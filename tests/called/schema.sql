CREATE TABLE page (address TEXT PRIMARY KEY, body TEXT NOT NULL) STRICT, WITHOUT ROWID;

CREATE INDEX page_size ON page (size(body));
