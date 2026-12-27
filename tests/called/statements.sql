-- function: size(TEXT) INTEGER
-- function: fetched(address TEXT) [IO] TEXT

-- name: largest
SELECT address, size(body) AS size FROM page ORDER BY size(body) DESC LIMIT 1;

-- name: fetch
INSERT INTO page (address, body) VALUES (:address, fetched(:address));
