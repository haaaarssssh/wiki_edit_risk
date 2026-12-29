-- Choose the edits for the model, and mark which part of the test each one belongs to.
-- {train_start}, {validation_start} and {test_start} are filled in from config.py.
WITH newest AS (
    SELECT MAX(edited_at) AS newest_edit_at FROM fact_edit
)
SELECT
    fact_edit.*,
    CASE
        WHEN edited_at < '{validation_start}' THEN 'train'
        WHEN edited_at < '{test_start}' THEN 'validation'
        ELSE 'test'
    END AS split
FROM fact_edit
CROSS JOIN newest
WHERE edited_at >= '{train_start}'
  -- Edits from the last 48 hours may still be reverted, so their label is not final.
  AND edited_at < newest_edit_at - INTERVAL 48 HOURS
