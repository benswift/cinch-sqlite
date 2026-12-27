-- type: habit.day Date

-- name: add-day
INSERT INTO habit (name, day) VALUES (:name, :day);

-- aggregate: streak(day Date) INTEGER

-- name: streaks
SELECT name, count(*) AS days, streak(day ORDER BY day) AS longest
FROM habit
GROUP BY name
ORDER BY longest DESC;

-- name: day-by-day
SELECT day, streak(day) OVER (ORDER BY day) AS longest FROM habit WHERE name = :name;
