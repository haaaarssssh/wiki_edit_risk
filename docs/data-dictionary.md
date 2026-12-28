# Data dictionary

All times are in UTC. An empty value is stored as NULL.

## edits

Where: `data/clean/edits/<wiki>/`, in Parquet, with one folder per year.
One row is one edit. Made by `batch/load_history.py` in step 1.

| Column | Type | Meaning | Known at the moment of the edit? |
|---|---|---|---|
| revision_id | bigint | The number Wikipedia gives to the edit | Yes |
| edited_at | timestamp | When the edit was saved | Yes |
| user_id | bigint | The user's number. NULL if the user was not logged in, or is hidden | Yes |
| user_name | string | User name at the time of the edit. For people not logged in, this is an IP address | Yes |
| is_anonymous | boolean | The user was not logged in, and the IP address was shown. NULL if not known | Yes |
| is_temporary | boolean | The user had a temporary account, the newer replacement for showing an IP address. The dump leaves it empty for anonymous users, so NULL is common | Yes |
| is_bot | boolean | The user was marked as a bot at the time of the edit | Yes |
| user_registered_at | timestamp | When the account was registered. NULL for people not logged in and for some old accounts | Yes |
| user_edit_count | bigint | Edits this user has made on this wiki so far. **It includes this edit**, so subtract 1 to get past edits. NULL for people not logged in | Yes, after subtracting 1 |
| page_id | bigint | The page's number. NULL for many edits on pages that were later deleted | Yes |
| page_title | string | Page title at the time of the edit | Yes |
| page_namespace | int | Kind of page at the time of the edit. 0 is an article, 1 is an article's talk page | Yes |
| page_created_at | timestamp | When the page was created | Yes |
| is_minor | boolean | The user ticked "minor edit" | Yes |
| text_bytes | bigint | Page size after the edit, in bytes | Yes |
| bytes_changed | bigint | Page size after the edit minus the size before it | Yes |
| is_page_deleted_later | boolean | The edit was removed because its page was deleted | **No. Never a feature** |
| is_reverted | boolean | A later edit put the page back to an exact older version, which undid this edit. It has no time limit | **No. Used to build the label** |
| seconds_to_revert | bigint | Seconds until the edit was undone. NULL if it was not | **No. Used to build the label** |
| year | int | Year of `edited_at`. It is also the folder name | Yes |

The label we want is "reverted within 48 hours". It is not stored yet.
It will be built from `is_reverted` and `seconds_to_revert`.

# Tables made in step 2

Where: `data/tables/<wiki>/<table>/`, in Parquet. Made by `batch/build_tables.py` and checked by `batch/check_tables.py`.
"Newest" means the value from the latest edit in the dump.

## fact_edit
One row is one edit. There is one folder per year.

| Column | Type | Meaning |
|---|---|---|
| revision_id | bigint | The edit's number. Unique |
| edited_at | timestamp | When the edit was saved |
| edit_date | date | Day of the edit. Points to `dim_date.date_day` |
| user_id | bigint | Points to `dim_user`. -1 means not logged in, or hidden |
| page_id | bigint | Points to `dim_page`. -1 means a deleted page without a number |
| page_namespace | int | Kind of page at the time of the edit. 0 is an article |
| is_anonymous, is_temporary, is_bot, is_minor | boolean | Same as in `edits` |
| past_edit_count | bigint | Edits this user made on this wiki before this one. 0 if the user is unknown |
| text_bytes, bytes_changed | bigint | Same as in `edits` |
| is_page_deleted_later | boolean | Same as in `edits`. **Never a feature** |
| is_reverted, seconds_to_revert | boolean, bigint | Same as in `edits`. **Never a feature** |
| is_reverted_48h | boolean | **The label.** True if the edit was undone within 48 hours |
| year | int | Year of the edit, and the folder name |

## dim_user
One row is one user, plus one row with `user_id` -1 for unknown users.

| Column | Type | Meaning |
|---|---|---|
| user_id | bigint | The user's number. Unique |
| user_name | string | Newest user name |
| is_bot | boolean | Newest bot status |
| registered_at | timestamp | When the account was registered. NULL for some old accounts |
| first_edit_at, last_edit_at | timestamp | First and last edit in the dump |
| edit_count | bigint | All edits in the dump. 0 for the unknown row |

## dim_page
One row is one page, plus one row with `page_id` -1 for unknown pages.

| Column | Type | Meaning |
|---|---|---|
| page_id | bigint | The page's number. Unique |
| page_title | string | Newest title. NULL for about 1,200 pages |
| page_namespace | int | Newest namespace |
| is_deleted | boolean | The newest edit was removed with its page |
| created_at | timestamp | When the page was created |
| first_edit_at, last_edit_at | timestamp | First and last edit in the dump |
| edit_count | bigint | All edits in the dump. 0 for the unknown row |

**Leakage warning:** `dim_user` and `dim_page` describe the end of the dump, not the moment of an old edit.
For training, use the columns in `fact_edit`. Never use `edit_count` or `last_edit_at` from a dimension table.

## dim_date
One row is one day, from the first edit to the last.

| Column | Type | Meaning |
|---|---|---|
| date_day | date | The day. Unique |
| year, month, day_of_month | int | Parts of the date |
| day_of_week | int | 1 is Monday, 7 is Sunday |
| day_name | string | For example, Monday |
| is_weekend | boolean | Saturday or Sunday |
