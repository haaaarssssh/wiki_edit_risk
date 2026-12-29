-- Compare predictions with the truth, for each split and each threshold.
-- An edit is flagged as risky when its score is at or above the threshold.
WITH steps AS (
    SELECT EXPLODE(SEQUENCE(1, 19)) AS step
),
thresholds AS (
    -- 0.05, 0.10, ... 0.95. Spark does not allow a calculation around EXPLODE itself.
    SELECT step / 20 AS threshold FROM steps
)
SELECT
    split,
    threshold,
    COUNT_IF(score >= threshold AND label = 1) AS correct_flags,
    COUNT_IF(score >= threshold AND label = 0) AS false_alarms,
    COUNT_IF(score < threshold AND label = 1) AS missed_reverts,
    COUNT_IF(score < threshold AND label = 0) AS correct_passes
FROM scored_edits
CROSS JOIN thresholds
GROUP BY split, threshold
ORDER BY split, threshold
