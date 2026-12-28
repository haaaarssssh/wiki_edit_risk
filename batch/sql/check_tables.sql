-- Each row is one rule. bad_rows must be 0 for every rule.
SELECT 'revision_id is repeated or missing' AS rule,
       COUNT(*) - COUNT(DISTINCT revision_id) AS bad_rows
FROM fact_edit
UNION ALL
SELECT 'edits lost or added', ABS((SELECT COUNT(*) FROM edits) - (SELECT COUNT(*) FROM fact_edit))
UNION ALL
SELECT 'user_id is repeated in dim_user', COUNT(*) - COUNT(DISTINCT user_id) FROM dim_user
UNION ALL
SELECT 'page_id is repeated in dim_page', COUNT(*) - COUNT(DISTINCT page_id) FROM dim_page
UNION ALL
SELECT 'date_day is repeated in dim_date', COUNT(*) - COUNT(DISTINCT date_day) FROM dim_date
UNION ALL
-- LEFT ANTI JOIN keeps only the edits that found no match.
SELECT 'edits without a matching user', COUNT(*)
FROM fact_edit LEFT ANTI JOIN dim_user ON fact_edit.user_id = dim_user.user_id
UNION ALL
SELECT 'edits without a matching page', COUNT(*)
FROM fact_edit LEFT ANTI JOIN dim_page ON fact_edit.page_id = dim_page.page_id
UNION ALL
SELECT 'edits without a matching date', COUNT(*)
FROM fact_edit LEFT ANTI JOIN dim_date ON fact_edit.edit_date = dim_date.date_day
