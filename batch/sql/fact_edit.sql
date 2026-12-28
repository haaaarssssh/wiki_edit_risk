-- One row per edit. user_id, page_id and edit_date point to the dimension tables.
SELECT
    revision_id,
    edited_at,
    CAST(edited_at AS DATE) AS edit_date,
    -- NULL never matches in a join, so missing ids become -1, the "unknown" row.
    COALESCE(user_id, -1) AS user_id,
    COALESCE(page_id, -1) AS page_id,
    page_namespace,

    is_anonymous,
    is_temporary,
    is_bot,
    -- The dump's number includes this edit, so subtract 1 to get edits made before it.
    COALESCE(user_edit_count - 1, 0) AS past_edit_count,

    is_minor,
    text_bytes,
    bytes_changed,

    -- Everything below is only known after the edit. Never use it as a model feature.
    is_page_deleted_later,
    is_reverted,
    seconds_to_revert,
    -- The label. COALESCE is needed because seconds_to_revert is NULL without a revert.
    COALESCE(is_reverted AND seconds_to_revert <= 48 * 60 * 60, FALSE) AS is_reverted_48h,

    year
FROM edits
