-- Which articles lose the largest share of their edits?
-- Pages with few edits are left out, because 1 revert out of 2 edits says little.
WITH page_totals AS (
    SELECT
        page_id,
        COUNT(*) AS edits,
        SUM(CAST(is_reverted_48h AS INT)) AS reverted_edits
    FROM fact_edit
    GROUP BY page_id
    HAVING COUNT(*) >= 200
)
SELECT
    dim_page.page_title,
    page_totals.edits,
    page_totals.reverted_edits,
    ROUND(100.0 * page_totals.reverted_edits / page_totals.edits, 1) AS reverted_percent
FROM page_totals
JOIN dim_page ON page_totals.page_id = dim_page.page_id
WHERE dim_page.page_namespace = 0
ORDER BY reverted_percent DESC, page_totals.edits DESC
LIMIT 10
