-- One row per page, with its newest known title and namespace.
SELECT
    page_id,
    MAX_BY(page_title, STRUCT(edited_at, revision_id)) AS page_title,
    MAX_BY(page_namespace, STRUCT(edited_at, revision_id)) AS page_namespace,
    MAX_BY(is_page_deleted_later, STRUCT(edited_at, revision_id)) AS is_deleted,
    MAX(page_created_at) AS created_at,
    MIN(edited_at) AS first_edit_at,
    MAX(edited_at) AS last_edit_at,
    COUNT(*) AS edit_count
FROM edits
WHERE page_id IS NOT NULL
GROUP BY page_id

UNION ALL

-- Some deleted pages have no page number. Their edits point to this row.
SELECT -1, 'unknown page', NULL, TRUE, NULL, NULL, NULL, 0
