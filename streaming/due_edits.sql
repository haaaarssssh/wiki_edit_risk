-- Scored edits that are old enough to check, and that we have not checked yet.
SELECT scored.revision_id
FROM scored
LEFT JOIN outcomes ON scored.revision_id = outcomes.revision_id
WHERE outcomes.revision_id IS NULL
  AND scored.edited_at <= $newest_allowed
ORDER BY scored.revision_id
