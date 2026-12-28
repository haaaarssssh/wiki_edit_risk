-- Which articles have the most edits? Namespace 0 means articles.
SELECT
    dim_page.page_title,
    COUNT(*) AS edits,
    COUNT(DISTINCT fact_edit.user_id) AS known_users
FROM fact_edit
JOIN dim_page ON fact_edit.page_id = dim_page.page_id
WHERE dim_page.page_namespace = 0
GROUP BY dim_page.page_id, dim_page.page_title
ORDER BY edits DESC
LIMIT 10
