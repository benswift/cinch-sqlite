ALTER TABLE post ADD COLUMN slug TEXT;

UPDATE post SET slug = slug(title);

CREATE UNIQUE INDEX post_slug ON post (slug);
