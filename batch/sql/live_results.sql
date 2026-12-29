-- Put the edit and its score together. {threshold} is filled in from the saved model.
SELECT
    live_edits.event_id,
    live_edits.revision_id,
    live_edits.edited_at,
    live_edits.user_name,
    live_edits.page_title,
    live_edits.page_namespace,
    live_edits.is_bot,
    live_edits.bytes_changed,
    scores.is_logged_out = 1 AS is_logged_out,
    ROUND(scores.risk_score, 4) AS risk_score,
    scores.risk_score >= {threshold} AS is_risky,
    CURRENT_TIMESTAMP() AS scored_at
FROM live_edits
JOIN scores ON live_edits.revision_id = scores.revision_id
