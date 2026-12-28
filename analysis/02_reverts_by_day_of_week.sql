-- Does the day of the week matter? Bots are left out because they work every day.
SELECT
    dim_date.day_of_week,
    dim_date.day_name,
    COUNT(*) AS edits,
    ROUND(100 * AVG(CAST(fact_edit.is_reverted_48h AS INT)), 2) AS reverted_percent
FROM fact_edit
JOIN dim_date ON fact_edit.edit_date = dim_date.date_day
WHERE NOT fact_edit.is_bot
GROUP BY dim_date.day_of_week, dim_date.day_name
ORDER BY dim_date.day_of_week
