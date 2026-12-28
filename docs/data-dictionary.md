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
