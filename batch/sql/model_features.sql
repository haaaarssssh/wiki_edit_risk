-- Turn edits into numbers for the model. Every input is also known for a live edit.
-- LOG1P(x) is log(1 + x). It makes huge values smaller, so that the step from 0 to 10
-- past edits counts for more than the step from 10,000 to 10,010.
WITH clean AS (
    SELECT
        *,
        -- IP addresses were replaced by temporary accounts in 2025. Both mean "not logged in".
        COALESCE(is_anonymous, FALSE) OR COALESCE(is_temporary, FALSE) AS is_logged_out,
        COALESCE(bytes_changed, 0) AS clean_bytes_changed,
        COALESCE(text_bytes, 0) AS clean_text_bytes
    FROM edits_for_model
)
SELECT
    revision_id,
    split,
    CAST(is_reverted_48h AS DOUBLE) AS label,

    CAST(is_logged_out AS DOUBLE) AS is_logged_out,
    CAST(is_bot AS DOUBLE) AS is_bot,
    CAST(is_minor AS DOUBLE) AS is_minor,
    -- A new temporary account is unknown to us in a live edit, so its count would be 0.
    -- Use 0 here too, so that training and live scoring agree.
    CASE WHEN is_logged_out THEN 0.0 ELSE LOG1P(past_edit_count) END AS log_past_edits,

    CAST(page_namespace = 0 AS DOUBLE) AS is_article,
    CAST(page_namespace % 2 = 1 AS DOUBLE) AS is_talk_page,
    -- If the whole page came from this edit, then the page is new.
    CAST(clean_text_bytes > 0 AND clean_text_bytes = clean_bytes_changed AS DOUBLE) AS is_new_page,

    LOG1P(clean_text_bytes) AS log_page_size,
    LOG1P(GREATEST(clean_bytes_changed, 0)) AS log_bytes_added,
    LOG1P(GREATEST(-clean_bytes_changed, 0)) AS log_bytes_removed
FROM clean
