-- Give live edits the same columns as fact_edit, so model_features.sql works for both.
SELECT
    live_edits.revision_id,
    'live' AS split,
    -- We cannot know this yet. Step 8 finds out after 48 hours.
    CAST(NULL AS BOOLEAN) AS is_reverted_48h,
    -- An IP address has dots (1.2.3.4) or colons (2001:db8::1). Names cannot have colons.
    live_edits.user_name RLIKE '^[0-9]{1,3}([.][0-9]{1,3}){3}$'
        OR live_edits.user_name RLIKE '^[0-9A-Fa-f]*:[0-9A-Fa-f:]+$' AS is_anonymous,
    -- Temporary accounts have names like ~2026-12345-67.
    live_edits.user_name LIKE '~2%' AS is_temporary,
    live_edits.is_bot,
    live_edits.is_minor,
    COALESCE(known_users.edit_count, 0) AS past_edit_count,
    live_edits.page_namespace,
    live_edits.text_bytes,
    live_edits.bytes_changed
FROM live_edits
LEFT JOIN known_users ON live_edits.user_name = known_users.user_name
