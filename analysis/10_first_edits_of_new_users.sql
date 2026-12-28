-- How often is a new user's very first edit reverted, for each year?
WITH numbered AS (
    SELECT
        year,
        is_bot,
        is_reverted_48h,
        ROW_NUMBER() OVER (
            PARTITION BY user_id ORDER BY edited_at, revision_id
        ) AS edit_number
    FROM fact_edit
    WHERE user_id <> -1
)
SELECT
    year,
    COUNT(*) AS new_users,
    ROUND(100 * AVG(CAST(is_reverted_48h AS INT)), 2) AS first_edit_reverted_percent
FROM numbered
WHERE edit_number = 1 AND NOT is_bot
GROUP BY year
ORDER BY year
