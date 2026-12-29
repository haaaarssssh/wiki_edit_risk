-- Scored edits for each hour. 48 hours is enough to see day and night.
SELECT
    DATE_TRUNC('hour', edited_at) AS hour,
    COUNT_IF(NOT is_risky) AS "Not flagged",
    COUNT_IF(is_risky) AS "Flagged as risky"
FROM scored
WHERE edited_at >= (SELECT MAX(edited_at) FROM scored) - INTERVAL 48 HOURS
GROUP BY hour
ORDER BY hour
