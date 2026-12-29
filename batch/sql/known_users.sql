-- Live edits have a user name but no user id, so we need one row per name.
-- GROUP BY makes sure of that. Two rows with one name would repeat edits in the join.
SELECT user_name, MAX(edit_count) AS edit_count
FROM dim_user
WHERE user_id <> -1 AND user_name IS NOT NULL
GROUP BY user_name
