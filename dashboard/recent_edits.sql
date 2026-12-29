-- The newest scored edits, with their outcome if we have already checked it.
SELECT
    scored.edited_at,
    scored.page_title,
    CASE
        WHEN scored.is_bot THEN 'bot'
        WHEN scored.is_logged_out THEN 'logged out'
        ELSE 'registered'
    END AS user_type,
    scored.bytes_changed,
    scored.risk_score,
    CASE WHEN scored.is_risky THEN 'risky' ELSE '' END AS flag,
    COALESCE(outcomes.outcome, 'not checked yet') AS outcome,
    scored.revision_id
FROM scored
LEFT JOIN outcomes ON scored.revision_id = outcomes.revision_id
ORDER BY scored.edited_at DESC, scored.revision_id DESC
LIMIT 50
