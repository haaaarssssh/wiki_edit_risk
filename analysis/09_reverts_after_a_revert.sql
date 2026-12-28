-- If the edit before on the same page was reverted, is this edit more at risk?
-- This is analysis only. At the moment of a live edit, we may not know yet that the
-- edit before it will be reverted, so this must not be copied into the model as it is.
WITH with_previous AS (
    SELECT
        is_reverted_48h,
        LAG(is_reverted_48h) OVER (
            PARTITION BY page_id ORDER BY edited_at, revision_id
        ) AS previous_was_reverted
    FROM fact_edit
    WHERE page_id <> -1
)
SELECT
    previous_was_reverted,
    COUNT(*) AS edits,
    ROUND(100 * AVG(CAST(is_reverted_48h AS INT)), 2) AS reverted_percent
FROM with_previous
WHERE previous_was_reverted IS NOT NULL
GROUP BY previous_was_reverted
ORDER BY previous_was_reverted
