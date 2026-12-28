-- How did the number of edits change from one month to the next? Newest 12 months.
WITH monthly_totals AS (
    SELECT dim_date.year, dim_date.month, COUNT(*) AS edits
    FROM fact_edit
    JOIN dim_date ON fact_edit.edit_date = dim_date.date_day
    GROUP BY dim_date.year, dim_date.month
),
with_previous AS (
    -- LAG reads a value from the row before, here the month before.
    SELECT
        year,
        month,
        edits,
        LAG(edits) OVER (ORDER BY year, month) AS previous_edits
    FROM monthly_totals
)
SELECT
    year,
    month,
    edits,
    previous_edits,
    ROUND(100.0 * (edits - previous_edits) / previous_edits, 1) AS change_percent
FROM with_previous
ORDER BY year DESC, month DESC
LIMIT 12
