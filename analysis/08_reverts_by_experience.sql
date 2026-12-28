-- Are users with more past edits reverted less often? Bots and unknown users are left out.
WITH grouped AS (
    SELECT
        CASE
            WHEN past_edit_count = 0 THEN '1. first edit'
            WHEN past_edit_count < 10 THEN '2. 1 to 9'
            WHEN past_edit_count < 100 THEN '3. 10 to 99'
            WHEN past_edit_count < 1000 THEN '4. 100 to 999'
            ELSE '5. 1000 or more'
        END AS past_edits,
        is_reverted_48h
    FROM fact_edit
    WHERE NOT is_bot AND user_id <> -1
)
SELECT
    past_edits,
    COUNT(*) AS edits,
    ROUND(100 * AVG(CAST(is_reverted_48h AS INT)), 2) AS reverted_percent
FROM grouped
GROUP BY past_edits
ORDER BY past_edits
