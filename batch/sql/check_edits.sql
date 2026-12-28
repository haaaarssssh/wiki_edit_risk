-- Basic health numbers for the saved edits.
SELECT
    count(*) AS saved_edits,
    count(revision_id) - count(DISTINCT revision_id) AS duplicate_ids,
    count_if(revision_id IS NULL) AS missing_ids,
    count_if(edited_at IS NULL) AS missing_dates,
    count_if(page_id IS NULL) AS missing_pages,
    count_if(is_reverted IS NULL) AS missing_labels
FROM edits
