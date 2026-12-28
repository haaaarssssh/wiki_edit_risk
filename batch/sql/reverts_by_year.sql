-- Share of edits that were reverted at any time, for each year.
SELECT
    year,
    count(*) AS edits,
    round(100 * count_if(is_reverted) / count(*), 2) AS reverted_percent
FROM edits
GROUP BY year
ORDER BY year
