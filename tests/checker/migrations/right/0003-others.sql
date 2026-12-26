CREATE INDEX person_name ON "person" ([name]);
CREATE VIEW grown AS SELECT name FROM person WHERE age > 17;
