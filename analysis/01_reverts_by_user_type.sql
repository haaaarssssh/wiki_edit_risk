-- Which kind of user is reverted most often within 48 hours?
SELECT
    CASE
        WHEN is_bot THEN 'bot'
        WHEN is_anonymous THEN 'not logged in'
        WHEN is_temporary THEN 'temporary account'
        WHEN user_id = -1 THEN 'hidden'
        ELSE 'registered'
    END AS user_type,
    COUNT(*) AS edits,
    ROUND(100 * AVG(CAST(is_reverted_48h AS INT)), 2) AS reverted_percent
FROM fact_edit
GROUP BY user_type
ORDER BY reverted_percent DESC
