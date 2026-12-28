-- One row per day, from the first edit to the last, including days with no edits.
WITH edit_range AS (
    SELECT
        MIN(CAST(edited_at AS DATE)) AS first_day,
        MAX(CAST(edited_at AS DATE)) AS last_day
    FROM edits
),
days AS (
    -- SEQUENCE makes a list of days, and EXPLODE turns the list into rows.
    SELECT EXPLODE(SEQUENCE(first_day, last_day)) AS date_day
    FROM edit_range
)
SELECT
    date_day,
    YEAR(date_day) AS year,
    MONTH(date_day) AS month,
    DAY(date_day) AS day_of_month,
    -- 1 is Monday and 7 is Sunday
    WEEKDAY(date_day) + 1 AS day_of_week,
    DATE_FORMAT(date_day, 'EEEE') AS day_name,
    WEEKDAY(date_day) >= 5 AS is_weekend
FROM days
