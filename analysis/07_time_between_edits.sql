-- How long do users wait between two edits, for bots and for people?
WITH with_previous AS (
    SELECT
        is_bot,
        edited_at,
        LAG(edited_at) OVER (
            PARTITION BY user_id ORDER BY edited_at, revision_id
        ) AS previous_edited_at
    FROM fact_edit
    WHERE user_id <> -1
)
SELECT
    is_bot,
    COUNT(*) AS gaps,
    -- The median is used because a few gaps of many years would pull the average up.
    MEDIAN(DATE_DIFF('second', previous_edited_at, edited_at)) AS median_seconds
FROM with_previous
WHERE previous_edited_at IS NOT NULL
GROUP BY is_bot
ORDER BY is_bot
