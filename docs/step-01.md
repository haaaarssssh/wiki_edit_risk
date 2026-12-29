# Step 1: loading the edit history

Wikimedia publishes the whole history of a wiki as one compressed text file. For Simple English Wikipedia that's 956 MB, with 78 columns per line and no header row. This step turns it into Parquet with one row per edit.

`batch/download.py` looks for the newest dump. It writes to a `.part` file and only renames it when the size is right, so a broken download can't pass for a finished one. `batch/load_history.py` splits the lines, checks them and saves the edits. The choice of columns is in `batch/sql/select_edits.sql`.

## Checking the load

Without a header, columns are found by position only. If Wikimedia added one in the middle, every value after it would shift and nothing would crash. So the job counts the columns on every line first and stops unless they all have 78.

`batch/count_lines.py` counts the lines again in plain Python, in case Spark splits lines differently than I expect.

| | |
|---|---|
| Lines, Spark | 15,272,744 |
| Lines, plain Python | 15,272,744 |
| Edits saved | 11,067,364 |
| Edits saved after running it again | 11,067,364 |
| Duplicate or missing revision ids | 0 |
| Reverted at any time | 14.06% |
| Reverted within 48 hours | 10.07% |

These are from the `2026-11` dump. One load took about 4 minutes 15 seconds on 4 cores, and the Parquet files take 457 MB.

## Things to know about the data

Some columns come in two versions. `page_title` is the title today, and `page_title_historical` is the title when the edit was made. I use the historical ones, because a model scoring a live edit can't know what happens later.

35,707 edits have no page number. All of them are on pages that were deleted later.

About 28% of the reverts happened after more than 48 hours, so `is_reverted` can't be used as the label by itself.

The newest edit in the November dump is from 1 December, 07:34 UTC. When leaving out the last 48 hours, go by the newest `edited_at` and not by the file name.

## If it fails

If the job dies with exit code 137 or `Java heap space`, it ran out of memory. Try `local[2]` instead of `local[4]`. If it complains about the 78 columns, compare `batch/columns.py` with the Wikimedia documentation.
