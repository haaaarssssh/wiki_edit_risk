-- The same question as before.sql. The only change is the BROADCAST hint.
-- The hint tells Spark to copy the small table to every worker, so that the 11 million
-- rows of fact_edit do not have to be sorted and moved.
SELECT /*+ BROADCAST(dim_page) */
    dim_page.page_namespace,
    dim_page.is_deleted,
    COUNT(*) AS edits,
    ROUND(100 * AVG(CAST(fact_edit.is_reverted_48h AS INT)), 2) AS reverted_percent
FROM fact_edit
JOIN dim_page ON fact_edit.page_id = dim_page.page_id
GROUP BY dim_page.page_namespace, dim_page.is_deleted
ORDER BY edits DESC, dim_page.page_namespace, dim_page.is_deleted
