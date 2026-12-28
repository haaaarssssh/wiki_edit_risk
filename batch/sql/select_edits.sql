-- Keep only edits, and only the columns we need. One row is one edit.
-- "_historical" columns hold the value at the time of the edit. The columns without
-- that word hold today's value, which a live model could not know (data leakage).
-- The dump writes a missing value as empty text. CAST turns empty text into NULL
-- for numbers, dates and booleans. Text columns need NULLIF to do the same.
SELECT
    CAST(revision_id AS BIGINT) AS revision_id,
    CAST(event_timestamp AS TIMESTAMP) AS edited_at,

    CAST(event_user_id AS BIGINT) AS user_id,
    NULLIF(event_user_text_historical, '') AS user_name,
    CAST(event_user_is_anonymous AS BOOLEAN) AS is_anonymous,
    CAST(event_user_is_temporary AS BOOLEAN) AS is_temporary,
    -- This column lists the reasons why the user is a bot. Empty means not a bot.
    event_user_is_bot_by_historical <> '' AS is_bot,
    CAST(event_user_registration_timestamp AS TIMESTAMP) AS user_registered_at,
    CAST(event_user_revision_count AS BIGINT) AS user_edit_count,

    CAST(page_id AS BIGINT) AS page_id,
    NULLIF(page_title_historical, '') AS page_title,
    CAST(page_namespace_historical AS INT) AS page_namespace,
    CAST(page_creation_timestamp AS TIMESTAMP) AS page_created_at,

    CAST(revision_minor_edit AS BOOLEAN) AS is_minor,
    CAST(revision_text_bytes AS BIGINT) AS text_bytes,
    CAST(revision_text_bytes_diff AS BIGINT) AS bytes_changed,

    -- These three are only known after the edit. Never use them as model features.
    CAST(revision_is_deleted_by_page_deletion AS BOOLEAN) AS is_page_deleted_later,
    CAST(revision_is_identity_reverted AS BOOLEAN) AS is_reverted,
    CAST(revision_seconds_to_identity_revert AS BIGINT) AS seconds_to_revert,

    YEAR(CAST(event_timestamp AS TIMESTAMP)) AS year
FROM raw_events
WHERE event_entity = 'revision'
  AND event_type = 'create'
