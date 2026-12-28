-- Who made the most edits in each year, not counting accounts marked as bots?
WITH yearly_totals AS (
    SELECT year, user_id, COUNT(*) AS edits
    FROM fact_edit
    WHERE NOT is_bot AND user_id <> -1
    GROUP BY year, user_id
),
ranked AS (
    -- ROW_NUMBER gives 1 to the user with the most edits, and starts again each year.
    SELECT
        year,
        user_id,
        edits,
        ROW_NUMBER() OVER (PARTITION BY year ORDER BY edits DESC, user_id) AS place
    FROM yearly_totals
)
SELECT ranked.year, dim_user.user_name, ranked.edits
FROM ranked
JOIN dim_user ON ranked.user_id = dim_user.user_id
WHERE ranked.place = 1
ORDER BY ranked.year
