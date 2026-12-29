-- Compare the predictions with what really happened, for the model and the simple rule.
-- Deleted edits are left out, because Wikipedia no longer shows whether they were reverted.
WITH checked AS (
    SELECT
        scored.is_risky,
        scored.is_logged_out,
        outcomes.outcome = 'reverted' AS was_reverted
    FROM scored
    JOIN outcomes ON scored.revision_id = outcomes.revision_id
    WHERE outcomes.outcome <> 'deleted'
),
predictions AS (
    SELECT 'simple rule' AS name, is_logged_out AS flagged, was_reverted FROM checked
    UNION ALL
    SELECT 'model' AS name, is_risky AS flagged, was_reverted FROM checked
)
SELECT
    name,
    COUNT_IF(flagged AND was_reverted) AS correct_flags,
    COUNT_IF(flagged AND NOT was_reverted) AS false_alarms,
    COUNT_IF(NOT flagged AND was_reverted) AS missed_reverts,
    COUNT_IF(NOT flagged AND NOT was_reverted) AS correct_passes
FROM predictions
GROUP BY name
ORDER BY name DESC
