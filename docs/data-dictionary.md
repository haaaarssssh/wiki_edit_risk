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

# Model features (step 5)

Made by `batch/sql/model_features.sql`. This table is not saved. All features are numbers, and yes/no features are 1 or 0.
`log` means log(1 + x), which makes very large values smaller.

| Column | Meaning |
|---|---|
| revision_id | The edit's number. Not a feature |
| split | train, validation or test. Not a feature |
| label | 1 if the edit was reverted within 48 hours. Not a feature |
| is_logged_out | 1 for an IP address or a temporary account |
| is_bot | 1 if the user was marked as a bot |
| is_minor | 1 if the edit was marked as minor |
| log_past_edits | log of the user's past edits. 0 for logged-out people |
| is_article | 1 if the page is an article |
| is_talk_page | 1 if the page is a discussion page |
| is_new_page | 1 if the edit created the page |
| log_page_size | log of the page size in bytes, after the edit |
| log_bytes_added | log of the bytes added. 0 if the page got smaller |
| log_bytes_removed | log of the bytes removed. 0 if the page got bigger |

# Kafka topic edits-&lt;wiki&gt; (step 6)

One message is one live edit, in JSON, exactly as Wikimedia sent it. Kafka keeps it for 7 days.
An edit can be there twice. These are the fields that we use, or will use.

| Field | Meaning |
|---|---|
| meta.id | Different for every event. Used to remove repeats |
| meta.dt | When the event was created, in UTC |
| type | `edit`, or `new` for a new page |
| wiki | The wiki's name |
| timestamp | When the edit was saved, in seconds since 1970 |
| user | User name, temporary account name or IP address |
| bot, minor | Marked as a bot edit, or as a minor edit |
| namespace, title | Kind of page, and its title |
| length.old, length.new | Page size before and after. New pages have no `old` |
| revision.new | The edit's number. The same as `revision_id` in our tables |

# Scored live edits (step 7)

Where: `data/live/<wiki>/scored/`, in Parquet, with one folder per batch. One row is one live edit.

| Column | Type | Meaning |
|---|---|---|
| event_id | string | `meta.id` of the event. Unique |
| revision_id | bigint | The edit's number |
| edited_at | timestamp | When the edit was saved on the wiki |
| user_name | string | User name, temporary account name or IP address |
| page_title | string | Page title at the time of the edit |
| page_namespace | int | Kind of page. 0 is an article |
| is_bot | boolean | Marked as a bot edit |
| bytes_changed | bigint | Page size after the edit minus the size before |
| is_logged_out | boolean | IP address or temporary account. This is also the simple rule's prediction |
| risk_score | double | The model's score, from 0 to 1. Higher means more risk |
| is_risky | boolean | True if the score is at or above the saved threshold |
| scored_at | timestamp | When our job scored the edit |
| batch_id | int | The number of the batch, and the folder name |

# Outcomes (step 8)

Where: `data/live/<wiki>/outcomes/`, in Parquet. One row is one checked edit.

| Column | Type | Meaning |
|---|---|---|
| revision_id | bigint | The edit's number. Matches `revision_id` in the scored edits |
| outcome | string | `reverted` if the edit has the mw-reverted tag, `kept` if not, `deleted` if Wikipedia no longer shows the edit |
| checked_at | timestamp | When we asked Wikipedia, in UTC |
