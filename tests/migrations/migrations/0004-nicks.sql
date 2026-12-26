-- skip duplicates: nobody has taken another person's nick so far
CREATE UNIQUE INDEX person_nick ON person (nick);
