-- One row per user, with their newest known details.
-- MAX_BY(name, time) returns the name from the row with the latest time. Two edits can
-- share the same second, so revision_id decides which one is later.
SELECT
    user_id,
    MAX_BY(user_name, STRUCT(edited_at, revision_id)) AS user_name,
    MAX_BY(is_bot, STRUCT(edited_at, revision_id)) AS is_bot,
    MAX(user_registered_at) AS registered_at,
    MIN(edited_at) AS first_edit_at,
    MAX(edited_at) AS last_edit_at,
    COUNT(*) AS edit_count
FROM edits
WHERE user_id IS NOT NULL
GROUP BY user_id

UNION ALL

-- Edits by people who were not logged in, or are hidden, point to this row.
-- Its edit_count is 0 because these people share the row, so a total would mean nothing.
SELECT -1, 'unknown user', FALSE, NULL, NULL, NULL, 0
