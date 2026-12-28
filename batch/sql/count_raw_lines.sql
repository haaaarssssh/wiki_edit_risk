-- Count raw lines for each column count. A healthy file gives exactly one row.
-- SQL arrays start at 0: position 2 is event_entity and position 3 is event_type.
SELECT
    size(fields) AS column_count,
    count(*) AS line_count,
    count_if(fields[2] = 'revision' AND fields[3] = 'create') AS edit_count
FROM raw_lines
GROUP BY size(fields)
